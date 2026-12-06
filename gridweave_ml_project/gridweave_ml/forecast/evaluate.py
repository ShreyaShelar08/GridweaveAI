"""Forecast evaluation: proper metrics, honest baselines and a chronological back-test."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..data.weather import perturb_forecast, synthetic_weather
from ..pv.model import PlantSpec
from ..sim.plant import simulate_meter
from .models import PhysicsForecaster, SolarForecaster


def metrics(y_true: pd.Series, y_pred: pd.Series, capacity_kw: float, daylight: pd.Series | None = None) -> dict:
    """MAE/RMSE in kW, normalised versions in % of capacity. Daylight hours only (night is trivially zero)."""
    df = pd.DataFrame({"t": y_true, "p": y_pred}).dropna()
    if daylight is not None:
        df = df[daylight.reindex(df.index).fillna(False)]
    err = df["p"] - df["t"]
    return {"MAE_kW": float(err.abs().mean()), "RMSE_kW": float(np.sqrt((err ** 2).mean())),
            "nMAE_%": float(err.abs().mean() / capacity_kw * 100), "nRMSE_%": float(np.sqrt((err ** 2).mean()) / capacity_kw * 100),
            "bias_kW": float(err.mean()), "n": int(len(df))}


def pinball(y: pd.Series, q_pred: pd.Series, q: float) -> float:
    d = (y - q_pred).dropna()
    return float(np.maximum(q * d, (q - 1) * d).mean())


def interval_coverage(y: pd.Series, lo: pd.Series, hi: pd.Series, daylight: pd.Series) -> float:
    df = pd.DataFrame({"y": y, "lo": lo, "hi": hi}).dropna()
    df = df[daylight.reindex(df.index).fillna(False)]
    return float(((df["y"] >= df["lo"]) & (df["y"] <= df["hi"])).mean())


def make_synthetic_plant_data(spec: PlantSpec, start: str, end: str, seed: int = 0):
    """(actual weather, forecast weather, meter kW) for one plant -- synthetic, for demos and tests."""
    actual = synthetic_weather(spec.lat, spec.lon, start, end, seed=seed + spec.plant_id)
    fc = perturb_forecast(actual, spec.lat, spec.lon, seed=seed + 100 + spec.plant_id)
    meter = simulate_meter(actual, spec, seed=seed)
    return actual, fc, meter["kw"]


def backtest(specs: list[PlantSpec], start: str = "2024-01-01", end: str = "2025-07-01", test_days: int = 120,
             seed: int = 0, target: PlantSpec | None = None) -> dict:
    """Train on every plant except `target`'s test window, evaluate on the final `test_days` days of `target`.
    Returns {'table': metrics per method, 'predictions': DataFrame, 'coverage': float}.
    """
    target = target or specs[0]
    data = {s.plant_id: make_synthetic_plant_data(s, start, end, seed) for s in specs}
    cut = pd.Timestamp(end, tz="UTC") - pd.Timedelta(days=test_days)

    train = [(fc.loc[:cut - pd.Timedelta(hours=1)], s, kw.loc[:cut - pd.Timedelta(hours=1)])
             for s in specs for (_, fc, kw) in [data[s.plant_id]]]
    model = SolarForecaster().fit(train)

    _, fc_t, kw_t = data[target.plant_id]
    test_idx = fc_t.index[fc_t.index >= cut]
    hybrid = model.predict(fc_t.loc[test_idx], target)
    physics = PhysicsForecaster().predict(fc_t.loc[test_idx], target)
    y = kw_t.loc[test_idx]
    day = hybrid["physics_kw"].gt(0) | hybrid["kw_p50"].gt(0)

    hist = kw_t.loc[:cut - pd.Timedelta(hours=1)]
    persistence = kw_t.shift(24).loc[test_idx]                                    # same hour yesterday (real meter)
    clim = hist.groupby(hist.index.hour).mean()                                   # average for that hour of day
    climatology = pd.Series(clim.reindex(test_idx.hour).to_numpy(), index=test_idx)

    preds = pd.DataFrame({"actual_kw": y, "hybrid_p50": hybrid["kw_p50"], "hybrid_p10": hybrid["kw_p10"],
                          "hybrid_p90": hybrid["kw_p90"], "physics": physics["kw_p50"],
                          "persistence_24h": persistence, "climatology": climatology})
    rows = {name: metrics(y, preds[name], target.capacity_kw, day)
            for name in ["hybrid_p50", "physics", "persistence_24h", "climatology"]}
    table = pd.DataFrame(rows).T
    table["skill_vs_persistence_%"] = (1 - table["RMSE_kW"] / table.loc["persistence_24h", "RMSE_kW"]) * 100
    return {"table": table.round(3), "predictions": preds, "model": model,
            "coverage_p10_p90": interval_coverage(y, hybrid["kw_p10"], hybrid["kw_p90"], day),
            "pinball": {q: pinball(y[day], hybrid[c][day], q) for q, c in [(0.1, "kw_p10"), (0.5, "kw_p50"), (0.9, "kw_p90")]}}
