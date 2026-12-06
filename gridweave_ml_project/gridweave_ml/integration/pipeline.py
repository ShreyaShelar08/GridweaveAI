"""The two scheduled jobs.

DAILY  (run every night):  weather -> plant meter (simulator now, real inverters later) -> energy assignment
                           -> push readings to the backend -> issue the next-48h forecast
BILLING (run on the 1st):  for every active contract: total delivered energy of last month x price -> local invoice draft
                           -> ask the backend to generate the invoice -> reconcile both -> log
"""
from __future__ import annotations

import logging
from datetime import date

import pandas as pd

from ..allocation.allocator import ContractSpec, allocate_period
from ..billing.engine import compute_invoice, previous_month, reconcile
from ..config import get_settings
from ..data import weather as wx
from ..forecast.models import PhysicsForecaster, SolarForecaster
from ..pv.model import PlantSpec
from ..sim.buyer import simulate_load
from ..sim.plant import simulate_meter
from .store import Store

log = logging.getLogger("gridweave_ml")


class Pipeline:
    def __init__(self, client, store: Store | None = None, forecaster: SolarForecaster | None = None, offline: bool = False,
                 weather_provider=None):
        """weather_provider(spec: PlantSpec, hours: int) -> weather DataFrame (see data/weather.py for the columns).
        Pass YOUR irradiance forecaster here (wrap its GHI output with `weather_from_ghi`) to replace Open-Meteo's raw forecast."""
        self.client, self.store = client, store or Store()
        self.forecaster = forecaster or SolarForecaster()
        self.offline = offline
        self.weather_provider = weather_provider

    # -- helpers --------------------------------------------------------------------------------
    SIM_SEED = 7     # constant on purpose: the simulated meter must give the same value for the same hour on every run

    def _actual_weather(self, spec: PlantSpec, start: pd.Timestamp, end: pd.Timestamp) -> pd.DataFrame:
        """Past weather for [start, end). Hours already downloaded come from the local cache; only missing days are fetched."""
        idx = pd.date_range(start, end - pd.Timedelta(hours=1), freq="h", tz="UTC", name="ts")
        have = self.store.get_weather(spec.plant_id, idx)
        missing = idx.difference(have.index)
        if len(missing):
            d0, d1 = missing.min().floor("D"), missing.max().floor("D")
            if self.offline:
                w = wx.synthetic_weather(spec.lat, spec.lon, str(d0.date()), str((d1 + pd.Timedelta(days=1)).date()), seed=7)
            else:
                w = wx.fetch_actual(spec.lat, spec.lon, d0.date(), d1.date())
            w = w.loc[w.index.isin(missing)]
            self.store.save_weather(spec.plant_id, w)
            have = pd.concat([have, w]).sort_index()
        return have.reindex(idx).astype(float).ffill().bfill().fillna(0.0)

    def _forecast_weather(self, spec: PlantSpec, hours: int) -> pd.DataFrame:
        if self.weather_provider is not None:
            return self.weather_provider(spec, hours)
        if self.offline:
            now = pd.Timestamp.now(tz="UTC").floor("h")
            a = wx.synthetic_weather(spec.lat, spec.lon, str(now.date()), str((now + pd.Timedelta(hours=hours + 48)).date() + pd.Timedelta(days=1)), seed=11)
            return wx.perturb_forecast(a, spec.lat, spec.lon).loc[now: now + pd.Timedelta(hours=hours - 1)]
        from ..forecast.provider import get_weather_forecast
        return get_weather_forecast(spec, hours)

    # -- DAILY ----------------------------------------------------------------------------------
    def run_daily(self, days_back: int = 1, today: pd.Timestamp | None = None) -> dict:
        now = (today or pd.Timestamp.now(tz="UTC")).floor("D")
        plants = {int(p["id"]): p for p in self.client.plants()}
        contracts = [ContractSpec.from_api(c) for c in self.client.contracts() if c["status"] == "active"]
        try:
            buyers = {int(b["id"]): b for b in self.client.buyers()}
        except RuntimeError as e:                       # this account may not be allowed to list buyers
            log.warning("cannot read /buyers (%s): estimating buyer demand from the contract volume", e)
            buyers = {}
        for c in contracts:                              # fallback profile: demand = 1.25 x contracted energy, generic shape
            buyers.setdefault(c.buyer_id, {"id": c.buyer_id, "buyer_type": "other", "annual_demand_kwh": c.monthly_kwh * 12 * 1.25})
        report = {"plants": 0, "readings": {"inserted": 0, "skipped_duplicates": 0}, "forecast_rows": 0, "contracts": len(contracts)}

        for pid, plant in plants.items():
            spec = PlantSpec.from_api(plant)
            start, end = now - pd.Timedelta(days=days_back), now
            # Always simulate/assign from the 1st of the month, so the monthly volume cap is counted identically
            # whatever --days-back is used. Only hours from `start` are sent to the backend.
            calc_start = start.replace(day=1)
            weather = self._actual_weather(spec, calc_start, end)
            meter = simulate_meter(weather, spec, seed=self.SIM_SEED)                  # <- replace with real meter reads later
            gen_kwh = meter["kw"]                                                      # kW over 1 h == kWh
            mine = [c for c in contracts if c.plant_id == pid]
            deliver = pd.Series(0.0, index=gen_kwh.index)
            if mine:
                loads = {c.buyer_id: simulate_load(gen_kwh.index, buyers[c.buyer_id]["buyer_type"], float(buyers[c.buyer_id]["annual_demand_kwh"]),
                                                   seed=int(c.buyer_id))
                         for c in mine if c.buyer_id in buyers}
                alloc = allocate_period(gen_kwh, [c for c in mine if c.buyer_id in loads], loads)
                for c in mine:
                    if f"delivered_{c.contract_id}" in alloc:
                        self.store.save_allocations(c.contract_id, pid, c.buyer_id, alloc)
                deliver = alloc["delivered_total"]
            items = [self.client.reading_item(pid, ts, gen_kwh[ts], deliver[ts]) for ts in gen_kwh.index if ts >= start]
            r = self.client.push_readings(items)
            report["readings"]["inserted"] += r["inserted"]
            report["readings"]["skipped_duplicates"] += r["skipped_duplicates"]
            for bad in r.get("rejected", []):
                msg = (f"plant {pid}: the backend could NOT store the reading at {bad['timestamp']} "
                       f"(generated {bad['kwh_generated']}, delivered {bad['kwh_delivered']}). Read the backend terminal for the error.")
                log.error(msg)
                report.setdefault("warnings", []).append(msg)
            report["readings"]["rejected"] = report["readings"].get("rejected", 0) + len(r.get("rejected", []))
            if mine and r["skipped_duplicates"]:
                msg = (f"plant {pid}: {r['skipped_duplicates']} readings already exist in the backend and were NOT updated. "
                       "If they were saved before the contract became active their kwh_delivered is still 0 and billing will "
                       "ignore that energy. Delete those readings (or ask for an upsert endpoint) and run again.")
                log.warning(msg)
                report.setdefault("warnings", []).append(msg)
            if not mine:
                report.setdefault("warnings", []).append(f"plant {pid}: no active contract, so delivered energy is 0")

            fc = (self.forecaster if self.forecaster.fitted else PhysicsForecaster()).predict(self._forecast_weather(spec, 48), spec)
            self.store.save_forecast(pid, pd.Timestamp.now(tz="UTC"), fc)
            report["forecast_rows"] += len(fc)
            report["plants"] += 1
            log.info("plant %s: %s readings, forecast issued", pid, len(items))
        return report

    def _find_invoice(self, contract_id: int, start: date, end: date, error_text: str = "") -> tuple[dict | None, str]:
        """Find the invoice that already covers this period. Returns (invoice or None, reason if not found)."""
        import re
        try:
            invoices = self.client.invoices()
        except Exception as e:                                           # noqa: BLE001 - report instead of hiding it
            return None, f"could not read the invoice list from the backend: {e}"
        mine = [i for i in invoices if int(i["contract_id"]) == int(contract_id)]
        m = re.search(r"#\s*(\d+)", error_text or "")                    # backend message: "overlaps existing invoice #1"
        if m:
            for i in mine:
                if int(i["id"]) == int(m.group(1)):
                    return i, ""
        for i in mine:                                                   # exact period
            if str(i["period_start"])[:10] == str(start) and str(i["period_end"])[:10] == str(end):
                return i, ""
        for i in mine:                                                   # any overlapping period
            if str(i["period_start"])[:10] <= str(end) and str(i["period_end"])[:10] >= str(start):
                return i, ""
        return None, f"no invoice for contract {contract_id} was found in the backend's list ({len(invoices)} invoices visible to this account)"

    # -- BILLING --------------------------------------------------------------------------------
    def run_billing(self, period: tuple[date, date] | None = None, today: date | None = None, call_backend: bool = True) -> list[dict]:
        start, end = period or previous_month(today or date.today())
        results, backend = [], {}
        tax = get_settings().default_tax_percent
        for c in [ContractSpec.from_api(c) for c in self.client.contracts() if c["status"] == "active"]:
            delivered = self.store.delivered_series(c.contract_id)
            draft = compute_invoice(c.contract_id, delivered, c.price_per_kwh, start, end, tax)
            if float(draft.kwh_billed) <= 0:
                self.store.log_billing(pd.Timestamp.now(tz="UTC"), draft, None, "skipped", "no delivered energy in period")
                results.append({"contract_id": c.contract_id, "status": "skipped", "reason": "no delivered energy"})
                continue
            if not call_backend:
                self.store.log_billing(pd.Timestamp.now(tz="UTC"), draft, None, "draft_only")
                results.append({"contract_id": c.contract_id, "status": "draft_only", "draft": draft.as_dict()})
                continue
            existing = False
            try:
                inv = self.client.generate_invoice(c.contract_id, start, end)
            except RuntimeError as e:
                inv, why = self._find_invoice(c.contract_id, start, end, str(e))   # already billed? compare with that one
                if inv is None:
                    self.store.log_billing(pd.Timestamp.now(tz="UTC"), draft, None, "backend_error", f"{e} | {why}")
                    results.append({"contract_id": c.contract_id, "status": "backend_error", "error": str(e), "why_no_comparison": why,
                                    "draft": draft.as_dict()})
                    continue
                existing = True
            rec = reconcile(draft, inv)
            if existing:
                rec["note"] = "This period was already invoiced; compared with the existing invoice instead of creating a new one."
            self.store.log_billing(pd.Timestamp.now(tz="UTC"), draft, inv.get("id"), "reconciled" if rec["match"] else "MISMATCH", str(rec["diff"]))
            results.append({"contract_id": c.contract_id, "status": "reconciled" if rec["match"] else "MISMATCH", **rec, "draft": draft.as_dict()})
        return results
