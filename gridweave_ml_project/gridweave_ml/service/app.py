"""HTTP service exposing the ML pipeline. Srushti's `app/services/ml_client.py` can call these endpoints
(or import the functions directly). The pydantic models below ARE the data contract between the two services.

Run:  uvicorn gridweave_ml.service.app:app --port 8100
"""
from __future__ import annotations

import os
from datetime import date

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from ..allocation.allocator import ContractSpec, allocate_period, contract_feasibility
from ..billing.engine import compute_invoice
from ..config import get_settings
from ..data import weather as wx
from ..forecast.models import SolarForecaster
from ..matching.matcher import rank_plants, recommend_price
from ..pv.model import PlantSpec
from ..sim.buyer import simulate_load

app = FastAPI(title="GridWeave ML service", version="0.1.0")
MODEL_PATH = os.path.join(get_settings().data_dir, "forecaster.joblib")


def _forecaster() -> SolarForecaster:
    return SolarForecaster.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else SolarForecaster()


class PlantIn(BaseModel):
    id: int
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    capacity_kw: float = Field(gt=0)
    ask_price_per_kwh: float | None = None
    city: str | None = ""


class ForecastRequest(BaseModel):
    plant: PlantIn
    hours: int = Field(24, ge=1, le=168)


class ForecastPoint(BaseModel):
    timestamp: str
    kw_p10: float
    kw_p50: float
    kw_p90: float
    kwh_p50: float


class ForecastResponse(BaseModel):
    plant_id: int
    model: str
    points: list[ForecastPoint]


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": os.path.exists(MODEL_PATH)}


@app.post("/forecast", response_model=ForecastResponse)
def forecast(req: ForecastRequest):
    spec = PlantSpec.from_api(req.plant.model_dump())
    try:
        weather = wx.fetch_forecast(spec.lat, spec.lon, hours=req.hours)
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=f"weather source unavailable: {e}")
    model = _forecaster()
    fc = model.predict(weather, spec)
    pts = [ForecastPoint(timestamp=ts.isoformat(), kw_p10=round(r.kw_p10, 3), kw_p50=round(r.kw_p50, 3),
                         kw_p90=round(r.kw_p90, 3), kwh_p50=round(r.kwh_p50, 3)) for ts, r in fc.iterrows()]
    return ForecastResponse(plant_id=req.plant.id, model="hybrid" if model.fitted else "physics", points=pts)


class BuyerIn(BaseModel):
    id: int
    buyer_type: str = "other"
    annual_demand_kwh: float = Field(gt=0)
    max_price_per_kwh: float = Field(gt=0)
    city: str = ""


class MatchRequest(BaseModel):
    buyer: BuyerIn
    plants: list[PlantIn]
    top_n: int | None = None


@app.post("/matches")
def matches(req: MatchRequest):
    plants = [p.model_dump() for p in req.plants]
    for p in plants:
        p["ask_price_per_kwh"] = p["ask_price_per_kwh"] or 0.0
    return rank_plants(req.buyer.model_dump(), plants, req.top_n)


class PriceRequest(BaseModel):
    plant: PlantIn
    peer_prices: list[float] | None = None


@app.post("/price-recommendation")
def price(req: PriceRequest):
    return recommend_price(req.plant.model_dump(), req.peer_prices)


class AllocContract(BaseModel):
    contract_id: int
    buyer_id: int
    price_per_kwh: float
    monthly_kwh: float
    start_date: date
    end_date: date
    buyer_type: str = "other"
    annual_demand_kwh: float


class AllocateRequest(BaseModel):
    plant_id: int
    generation_kwh: dict[str, float]           # ISO hour-start (UTC) -> kWh generated
    contracts: list[AllocContract]


@app.post("/allocate")
def allocate(req: AllocateRequest):
    gen = pd.Series(req.generation_kwh)
    gen.index = pd.DatetimeIndex(pd.to_datetime(gen.index, utc=True))
    gen = gen.sort_index()
    specs = [ContractSpec(c.contract_id, req.plant_id, c.buyer_id, c.price_per_kwh, c.monthly_kwh, c.start_date, c.end_date) for c in req.contracts]
    loads = {c.buyer_id: simulate_load(gen.index, c.buyer_type, c.annual_demand_kwh) for c in req.contracts}
    out = allocate_period(gen, specs, loads)
    return {"rows": [{"timestamp": ts.isoformat(), **{k: round(float(v), 4) for k, v in r.items()}} for ts, r in out.iterrows()]}


class BillRequest(BaseModel):
    contract_id: int
    price_per_kwh: float
    period_start: date
    period_end: date
    delivered_kwh: dict[str, float]
    tax_percent: float = 18.0


@app.post("/bill")
def bill(req: BillRequest):
    s = pd.Series(req.delivered_kwh)
    s.index = pd.DatetimeIndex(pd.to_datetime(s.index, utc=True))
    return compute_invoice(req.contract_id, s, req.price_per_kwh, req.period_start, req.period_end, req.tax_percent).as_dict()
