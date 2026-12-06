"""ENERGY ASSIGNMENT: decide, hour by hour, how much of a plant's generation each contract receives.

Rules (applied every hour, in time order):
  1. A contract can only receive what its buyer actually consumes that hour (virtual PPA settles on matched energy).
  2. A contract can never exceed its monthly volume (monthly_kwh); the cap resets each calendar month.
  3. A contract is only served between its start_date and end_date.
  4. If supply is short, energy is shared pro-rata to each contract's weight (default: its monthly_kwh)
     using water-filling: whatever a satisfied contract does not use is redistributed to the others.
  5. Whatever nobody can take is reported as `surplus` (energy that stays with the seller).

The backend only allows ONE active contract per plant, so in production this reduces to
delivered = min(generation, buyer load, remaining monthly volume) -- the multi-contract logic is there for later.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

EPS = 1e-9


@dataclass(frozen=True)
class ContractSpec:
    contract_id: int
    plant_id: int
    buyer_id: int
    price_per_kwh: float
    monthly_kwh: float
    start_date: date
    end_date: date
    weight: float | None = None

    @classmethod
    def from_api(cls, c: dict) -> "ContractSpec":
        """Build from the backend's ContractOut JSON."""
        return cls(int(c["id"]), int(c["plant_id"]), int(c["buyer_id"]), float(c["price_per_kwh"]), float(c["monthly_kwh"]),
                   date.fromisoformat(str(c["start_date"])[:10]), date.fromisoformat(str(c["end_date"])[:10]))


def waterfill(supply: float, demands: dict[int, float], weights: dict[int, float]) -> dict[int, float]:
    """Share `supply` between claimants, never giving anyone more than their demand."""
    alloc = {k: 0.0 for k in demands}
    active = {k for k, d in demands.items() if d > EPS and weights.get(k, 0) > 0}
    remaining = float(supply)
    while remaining > EPS and active:
        total_w = sum(weights[k] for k in active)
        done = set()
        given = 0.0
        for k in list(active):
            want = demands[k] - alloc[k]
            share = remaining * weights[k] / total_w
            g = min(share, want)
            alloc[k] += g
            given += g
            if demands[k] - alloc[k] <= EPS:
                done.add(k)
        remaining -= given
        if not done:                      # everyone took their full share: supply exhausted
            break
        active -= done
    return alloc


def allocate_period(generation_kwh: pd.Series, contracts: list[ContractSpec], loads_kwh: dict[int, pd.Series]) -> pd.DataFrame:
    """generation_kwh: plant energy per hour (index = start of hour, UTC). loads_kwh: buyer_id -> kWh per hour.

    Returns a DataFrame indexed by hour with, per contract id c:  delivered_<c>, shortfall_<c>
    (shortfall = buyer demand that this contract could not cover) plus `generated`, `delivered_total`, `surplus`.
    """
    idx = generation_kwh.index
    cols = {}
    for c in contracts:
        cols[f"delivered_{c.contract_id}"] = np.zeros(len(idx))
        cols[f"shortfall_{c.contract_id}"] = np.zeros(len(idx))
    surplus = np.zeros(len(idx))
    used: dict[tuple[int, str], float] = {}              # (contract_id, 'YYYY-MM') -> kWh delivered so far
    gen = generation_kwh.clip(lower=0).to_numpy()
    month_keys = idx.strftime("%Y-%m")
    day_dates = idx.date
    load_arr = {c.buyer_id: loads_kwh[c.buyer_id].reindex(idx).fillna(0.0).clip(lower=0).to_numpy() for c in contracts}

    for i in range(len(idx)):
        demands, weights = {}, {}
        for c in contracts:
            if not (c.start_date <= day_dates[i] <= c.end_date):
                continue
            left = c.monthly_kwh - used.get((c.contract_id, month_keys[i]), 0.0)
            demands[c.contract_id] = max(0.0, min(load_arr[c.buyer_id][i], left))
            weights[c.contract_id] = c.weight if c.weight is not None else c.monthly_kwh
        got = waterfill(gen[i], demands, weights) if demands else {}
        for c in contracts:
            cid = c.contract_id
            if cid in got:
                cols[f"delivered_{cid}"][i] = got[cid]
                cols[f"shortfall_{cid}"][i] = max(0.0, load_arr[c.buyer_id][i] - got[cid])
                used[(cid, month_keys[i])] = used.get((cid, month_keys[i]), 0.0) + got[cid]
        surplus[i] = gen[i] - sum(got.values())

    out = pd.DataFrame(cols, index=idx)
    out["generated"] = gen
    out["delivered_total"] = out[[k for k in out.columns if k.startswith("delivered_")]].sum(axis=1)
    out["surplus"] = surplus
    return out


def contract_feasibility(forecast: pd.DataFrame, load_kwh: pd.Series, monthly_kwh: float) -> dict:
    """Can this plant realistically deliver `monthly_kwh` to this buyer? Uses the p10/p50/p90 forecast
    (one representative period; scale to a month). Used before a contract is accepted."""
    idx = forecast.index
    load = load_kwh.reindex(idx).fillna(0.0).to_numpy()
    out = {}
    hours = len(idx)
    for q, col in [("p10", "kw_p10"), ("p50", "kw_p50"), ("p90", "kw_p90")]:
        matched = np.minimum(forecast[col].to_numpy(), load).sum()          # kWh in the window
        out[f"expected_monthly_kwh_{q}"] = float(matched * (730.0 / hours))
    out["requested_monthly_kwh"] = float(monthly_kwh)
    out["coverage_of_request_p50"] = out["expected_monthly_kwh_p50"] / monthly_kwh if monthly_kwh else 0.0
    out["coverage_of_request_p10"] = out["expected_monthly_kwh_p10"] / monthly_kwh if monthly_kwh else 0.0
    out["verdict"] = ("comfortable" if out["coverage_of_request_p10"] >= 1.0 else
                      "achievable" if out["coverage_of_request_p50"] >= 1.0 else
                      "risky" if out["coverage_of_request_p50"] >= 0.8 else "unrealistic")
    return out
