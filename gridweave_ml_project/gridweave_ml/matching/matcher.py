"""Buyer <-> plant matching and price recommendation.

solar_match  = share of the buyer's hourly load that the plant's typical generation can cover
               (plant energy scaled to the buyer's total need, so a huge plant is not penalised for being huge)
Score (0-100) = 45 % solar_match + 30 % price + 15 % locality + 10 % size fit; x0.4 when above the buyer's max price,
and plants above the max price are always listed after the ones within budget.
The returned JSON matches what the frontend already understands: [{plant_id, score, reasons[...]}]
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from ..config import get_settings
from ..forecast.models import PhysicsForecaster
from ..pv.model import PlantSpec, clearsky_ghi
from ..sim.buyer import simulate_load


@lru_cache(maxsize=512)
def typical_week_kw(spec: PlantSpec, avg_clear_sky_index: float = 0.75) -> pd.Series:
    """A representative week of plant output (kW): physics model on clear-sky weather scaled by an average
    cloud factor. Cheap (no weather download) so the whole marketplace can be ranked instantly."""
    idx = pd.date_range("2025-03-03", periods=168, freq="h", tz="UTC")
    ghi = clearsky_ghi(idx, spec) * avg_clear_sky_index
    from ..data.weather import _decompose
    w = _decompose(ghi, spec.lat, spec.lon)
    w["temp_air"], w["wind_speed"], w["cloud_cover"] = 30.0, 2.0, 25.0
    return PhysicsForecaster().predict(w, spec)["kw_p50"]


def solar_match(spec: PlantSpec, buyer_type: str, annual_demand_kwh: float) -> tuple[float, float]:
    """Return (match fraction 0..1, plant_energy_scale_used)."""
    gen = typical_week_kw(spec)
    load = simulate_load(gen.index, buyer_type, annual_demand_kwh, seed=0)
    scale = min(1.0, load.sum() / max(gen.sum(), 1e-9))
    matched = np.minimum(gen.to_numpy() * scale, load.to_numpy()).sum()
    return float(matched / max(load.sum(), 1e-9)), float(scale)


def rank_plants(buyer: dict, plants: list[dict], top_n: int | None = None) -> list[dict]:
    """buyer: BuyerOut JSON (buyer_type, annual_demand_kwh, max_price_per_kwh, city).
    plants: PlantOut JSON list. Plants asking more than the buyer's max price are ranked but flagged."""
    need_monthly = float(buyer["annual_demand_kwh"]) / 12.0
    max_price = float(buyer["max_price_per_kwh"])
    city = str(buyer.get("city", "")).strip().lower()
    out = []
    for p in plants:
        spec = PlantSpec.from_api(p)
        sm, _ = solar_match(spec, buyer["buyer_type"], float(buyer["annual_demand_kwh"]))
        ask = float(p["ask_price_per_kwh"])
        price_score = float(np.clip((max_price - ask) / max(max_price * 0.5, 1e-9), 0, 1)) if ask <= max_price else 0.0
        locality = 1.0 if str(p.get("city", "")).strip().lower() == city else 0.4
        plant_monthly = float(typical_week_kw(spec).sum()) * 730.0 / 168.0
        ratio = plant_monthly / max(need_monthly, 1e-9)
        size_fit = float(np.clip(min(ratio, 1 / ratio if ratio > 0 else 0) if ratio > 1 else ratio, 0, 1))
        score = 100 * (0.45 * sm + 0.30 * price_score + 0.15 * locality + 0.10 * size_fit)
        if ask > max_price:                      # the buyer's max price is a hard preference: heavy penalty
            score *= 0.4
        reasons = [f"Covers about {sm * 100:.0f}% of your hourly demand with solar"]
        reasons.append("Within your max price" if ask <= max_price else "Above your max price")
        if locality == 1.0:
            reasons.append("Same city as your facility")
        if size_fit >= 0.7:
            reasons.append("Plant size fits your demand")
        out.append({"plant_id": int(p["id"]), "score": round(score, 1), "solar_match": round(sm, 3),
                    "within_budget": ask <= max_price, "reasons": reasons})
    out.sort(key=lambda r: (r["within_budget"], r["score"]), reverse=True)   # in-budget plants always come first
    return out[:top_n] if top_n else out


def recommend_price(plant: dict, peer_prices: list[float] | None = None, discount_to_grid: float = 0.15) -> dict:
    """Suggest an asking price (INR/kWh).

    anchor = grid tariff x (1 - discount): buyers only switch if solar is cheaper than the grid.
    If other plants' asks are known, blend 70 % anchor / 30 % peer median.
    The grid tariff is a CONFIG PLACEHOLDER (GW_GRID_TARIFF): set it from the MSEDCL tariff research.
    """
    s = get_settings()
    anchor = s.grid_tariff_inr_kwh * (1 - discount_to_grid)
    rec = anchor if not peer_prices else 0.7 * anchor + 0.3 * float(np.median(peer_prices))
    return {"plant_id": int(plant["id"]), "recommended_price_per_kwh": round(rec, 2),
            "low": round(rec * 0.92, 2), "high": round(min(rec * 1.08, s.grid_tariff_inr_kwh * 0.97), 2),
            "basis": {"grid_tariff_inr_kwh": s.grid_tariff_inr_kwh, "discount_to_grid": discount_to_grid,
                      "peer_median": round(float(np.median(peer_prices)), 2) if peer_prices else None}}
