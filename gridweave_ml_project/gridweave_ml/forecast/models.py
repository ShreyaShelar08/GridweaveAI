"""Solar generation forecasters.

PhysicsForecaster : PV physics model on the weather forecast + a heuristic uncertainty band.
                    Works for a brand-new plant with ZERO history (cold start).
SolarForecaster   : hybrid. Physics model + gradient-boosting model that learns the RESIDUAL
                    (actual - physics) and its p10/p90 quantiles from past (forecast weather, meter) pairs.

Both return the same columns:  physics_kw, kw_p10, kw_p50, kw_p90, kwh_p50   (kWh of the hour = kW x 1 h)
"""
from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from ..pv.model import PlantSpec
from .features import FEATURES, build_features

QUANTILES = (0.1, 0.5, 0.9)


def _finish(phys_kw: np.ndarray, lo: np.ndarray, mid: np.ndarray, hi: np.ndarray, elevation: np.ndarray,
            spec: PlantSpec, index: pd.DatetimeIndex) -> pd.DataFrame:
    q = np.sort(np.vstack([lo, mid, hi]), axis=0)               # quantiles must not cross
    q = np.clip(q, 0.0, spec.ac_limit_kw)
    q[:, elevation <= 0] = 0.0                                   # no sun, no power
    return pd.DataFrame({"physics_kw": phys_kw, "kw_p10": q[0], "kw_p50": q[1], "kw_p90": q[2], "kwh_p50": q[1]}, index=index)


class PhysicsForecaster:
    """Cold-start model. Band is wider when the sky is cloudy (clouds are what we cannot predict well)."""

    def predict(self, weather: pd.DataFrame, spec: PlantSpec) -> pd.DataFrame:
        X, phys = build_features(weather, spec)
        p = phys["ac_kw"].to_numpy()
        cloud = weather["cloud_cover"].to_numpy() / 100.0
        lo = p * (0.85 - 0.45 * cloud)
        hi = p * (1.05 + 0.30 * cloud)
        return _finish(p, lo, p, hi, phys["elevation"].to_numpy(), spec, weather.index)


class SolarForecaster:
    def __init__(self, random_state: int = 0, max_iter: int = 250):
        self.random_state, self.max_iter = random_state, max_iter
        self.models: dict[float, HistGradientBoostingRegressor] = {}
        self.n_train_rows = 0

    @property
    def fitted(self) -> bool:
        return bool(self.models)

    def fit(self, datasets: list[tuple[pd.DataFrame, PlantSpec, pd.Series]]) -> "SolarForecaster":
        """datasets: list of (forecast_weather, plant_spec, actual_kw) -- one entry per plant (any lengths)."""
        Xs, ys = [], []
        for weather, spec, actual_kw in datasets:
            X, phys = build_features(weather, spec)
            y = (actual_kw.reindex(X.index) - phys["ac_kw"]) / spec.capacity_kw      # residual, capacity-normalised
            keep = (phys["elevation"] > 0) & y.notna()
            Xs.append(X[keep]); ys.append(y[keep])
        X, y = pd.concat(Xs), pd.concat(ys)
        self.n_train_rows = len(X)
        for q in QUANTILES:
            m = HistGradientBoostingRegressor(loss="quantile", quantile=q, max_iter=self.max_iter, learning_rate=0.06,
                                              max_leaf_nodes=24, min_samples_leaf=40, l2_regularization=1.0,
                                              random_state=self.random_state)
            self.models[q] = m.fit(X[FEATURES], y)
        return self

    def predict(self, weather: pd.DataFrame, spec: PlantSpec) -> pd.DataFrame:
        if not self.fitted:
            return PhysicsForecaster().predict(weather, spec)
        X, phys = build_features(weather, spec)
        base = phys["ac_kw"].to_numpy()
        cap = spec.capacity_kw
        pred = {q: base + self.models[q].predict(X[FEATURES]) * cap for q in QUANTILES}
        return _finish(base, pred[0.1], pred[0.5], pred[0.9], phys["elevation"].to_numpy(), spec, weather.index)

    def save(self, path: str) -> None:
        joblib.dump({"models": self.models, "n": self.n_train_rows}, path)

    @classmethod
    def load(cls, path: str) -> "SolarForecaster":
        d = joblib.load(path)
        obj = cls()
        obj.models, obj.n_train_rows = d["models"], d["n"]
        return obj
