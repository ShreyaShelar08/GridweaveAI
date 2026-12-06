"""ML adapter layer: REAL implementation (replaces the placeholder maths).

Same function names, arguments and return keys as the placeholder version, so the API routes and the frontend
do not change. Behind them now:
  forecast_generation : live weather forecast -> PV physics model (optionally your own irradiance model)
  recommend_price     : grid-tariff anchor limited by what buyers on the platform are willing to pay
  match_plants        : solar coverage of the buyer's hourly demand + price + locality + size

If the ML project cannot be imported (folder missing, a package not installed) or a call fails (for example no
internet for the weather), every function falls back to the original simple maths, so the app keeps working.

WHERE THE ML PROJECT IS FOUND
  default : a folder called  gridweave_ml_project  next to your  backend  folder
  other   : set the environment variable GW_ML_PROJECT to its full path
"""
import logging
import math
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

from ..models import Buyer, Plant

log = logging.getLogger("gridweave")

PERFORMANCE_RATIO = 0.8
KWH_PER_KWP_YEAR = 1600  # rough India average yield (used only by the fallback)

_ml_root = Path(os.environ.get("GW_ML_PROJECT") or Path(__file__).resolve().parents[3] / "gridweave_ml_project")
if str(_ml_root) not in sys.path:
    sys.path.insert(0, str(_ml_root))
try:
    from gridweave_ml.config import get_settings as _ml_settings
    from gridweave_ml.forecast.models import PhysicsForecaster, SolarForecaster
    from gridweave_ml.forecast.provider import get_weather_forecast
    from gridweave_ml.matching.matcher import rank_plants
    from gridweave_ml.pv.model import PlantSpec

    ML_AVAILABLE = True
except Exception as _e:  # noqa: BLE001
    ML_AVAILABLE = False
    log.warning("ML project not available (%s). Using the simple placeholder maths. Looked in: %s", _e, _ml_root)

_forecaster = None


def _get_forecaster():
    """Physics model by default. The learned correction is only used if GW_USE_HYBRID=1 and a trained model file exists
    (it must be trained on REAL plant data to be meaningful)."""
    global _forecaster
    if _forecaster is None:
        _forecaster = PhysicsForecaster()
        path = Path(_ml_settings().data_dir) / "forecaster.joblib"
        if os.environ.get("GW_USE_HYBRID") == "1" and path.exists():
            _forecaster = SolarForecaster.load(str(path))
    return _forecaster


# ------------------------------------------------------------------------------------------------ forecast
def forecast_generation(plant: Plant, hours: int) -> list[dict]:
    """Next `hours` hours of expected generation. predicted_kwh = energy of that hour (median forecast);
    the p10/p90 keys give the uncertainty band."""
    if ML_AVAILABLE:
        try:
            spec = PlantSpec(plant_id=int(plant.id), lat=float(plant.latitude), lon=float(plant.longitude),
                             capacity_kw=float(plant.capacity_kw))
            fc = _get_forecaster().predict(get_weather_forecast(spec, hours), spec)
            return [{"timestamp": ts.tz_convert("Asia/Kolkata").isoformat(),
                     "predicted_kwh": round(float(r.kwh_p50), 3),
                     "predicted_kwh_p10": round(float(r.kw_p10), 3),
                     "predicted_kwh_p90": round(float(r.kw_p90), 3)} for ts, r in fc.iterrows()]
        except Exception:  # noqa: BLE001
            log.exception("ML forecast failed for plant %s: using the placeholder forecast", getattr(plant, "id", "?"))
    return _placeholder_forecast(plant, hours)


def _placeholder_forecast(plant: Plant, hours: int) -> list[dict]:
    """Clear-sky bell curve between 06:00 and 18:00 local time (UTC+5:30)."""
    now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    start = now.replace(minute=0, second=0, microsecond=0)
    out = []
    for i in range(hours):
        t = start + timedelta(hours=i)
        kwh = plant.capacity_kw * PERFORMANCE_RATIO * math.sin(math.pi * (t.hour - 6) / 12) if 6 <= t.hour <= 18 else 0.0
        out.append({"timestamp": t.isoformat(), "predicted_kwh": round(max(kwh, 0), 3)})
    return out


# ------------------------------------------------------------------------------------------------ price
def recommend_price(plant: Plant, buyers: list[Buyer]) -> dict:
    """Ask no more than buyers on the platform will pay (median of their max prices) and always below the grid tariff
    (discounted 15 %). The grid tariff is a setting (GW_GRID_TARIFF): take it from the MSEDCL tariff research."""
    if ML_AVAILABLE:
        try:
            grid_anchor = _ml_settings().grid_tariff_inr_kwh * 0.85
            demand = median([float(b.max_price_per_kwh) for b in buyers]) if buyers else None
            price = min(max(min(grid_anchor, demand) if demand is not None else grid_anchor, 2.5), 7.0)
            return {
                "plant_id": plant.id,
                "recommended_price_per_kwh": round(price, 2),
                "range_low": round(price * 0.92, 2),
                "range_high": round(price * 1.08, 2),
                "basis": (f"lower of 85% of the grid tariff (Rs {_ml_settings().grid_tariff_inr_kwh:g}) and the median buyer "
                          f"max-price ({'Rs ' + format(demand, '.2f') if demand is not None else 'no buyers yet'})"),
            }
        except Exception:  # noqa: BLE001
            log.exception("ML price recommendation failed: using the placeholder")
    return _placeholder_price(plant, buyers)


def _placeholder_price(plant: Plant, buyers: list[Buyer]) -> dict:
    demand_signal = median([b.max_price_per_kwh for b in buyers]) if buyers else 4.0
    price = min(max(demand_signal, 2.5), 7.0)
    return {"plant_id": plant.id, "recommended_price_per_kwh": round(price, 2), "range_low": round(price * 0.9, 2),
            "range_high": round(price * 1.1, 2), "basis": "median buyer max-price (placeholder model)"}


# ------------------------------------------------------------------------------------------------ matching
def match_plants(buyer: Buyer, plants: list[Plant]) -> list[dict]:
    """Best matches first. score is 0..1: 45% how much of the buyer's hourly demand the plant's solar can cover,
    30% price, 15% same city, 10% size fit (x0.4 when above the buyer's max price)."""
    if ML_AVAILABLE and plants:
        try:
            btype = getattr(buyer, "buyer_type", "other")
            b = {"buyer_type": str(getattr(btype, "value", btype) or "other"), "annual_demand_kwh": float(buyer.annual_demand_kwh),
                 "max_price_per_kwh": float(buyer.max_price_per_kwh), "city": buyer.city or ""}
            ps = [{"id": p.id, "city": p.city or "", "latitude": float(p.latitude), "longitude": float(p.longitude),
                   "capacity_kw": float(p.capacity_kw), "ask_price_per_kwh": float(p.ask_price_per_kwh)} for p in plants]
            by_id = {p.id: p for p in plants}
            return [{"plant_id": r["plant_id"], "plant_name": by_id[r["plant_id"]].name,
                     "ask_price_per_kwh": by_id[r["plant_id"]].ask_price_per_kwh, "score": round(r["score"] / 100, 3),
                     "reasons": r["reasons"], "solar_match": r["solar_match"], "within_budget": r["within_budget"]}
                    for r in rank_plants(b, ps)]
        except Exception:  # noqa: BLE001
            log.exception("ML matching failed: using the placeholder")
    return _placeholder_match(buyer, plants)


def _placeholder_match(buyer: Buyer, plants: list[Plant]) -> list[dict]:
    results = []
    for p in plants:
        if p.ask_price_per_kwh <= buyer.max_price_per_kwh:
            price_fit = 1.0
        else:
            price_fit = max(0.0, 1 - (p.ask_price_per_kwh - buyer.max_price_per_kwh) / buyer.max_price_per_kwh)
        annual_gen = p.capacity_kw * KWH_PER_KWP_YEAR
        volume_fit = min(annual_gen, buyer.annual_demand_kwh) / max(annual_gen, buyer.annual_demand_kwh)
        results.append({"plant_id": p.id, "plant_name": p.name, "ask_price_per_kwh": p.ask_price_per_kwh,
                        "score": round(0.6 * price_fit + 0.4 * volume_fit, 3)})
    return sorted(results, key=lambda r: r["score"], reverse=True)
