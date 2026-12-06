"""Buyer load simulator: hourly demand (kW) of a factory / mall / hostel / office.

PROFILES hold the typical weekday shape per hour of day (local time, 0-23) and a weekend factor.
These are first-draft assumptions: replace them with Yash's researched buyer profiles.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PROFILES: dict[str, dict] = {
    "factory": {"weekend": 0.85, "shape": [0.70, 0.68, 0.68, 0.68, 0.70, 0.80, 0.95, 1.00, 1.00, 1.00, 1.00, 1.00,
                                           0.95, 1.00, 1.00, 1.00, 1.00, 0.98, 0.95, 0.90, 0.85, 0.80, 0.75, 0.72]},
    "mall": {"weekend": 1.20, "shape": [0.25, 0.22, 0.22, 0.22, 0.22, 0.25, 0.30, 0.40, 0.55, 0.70, 0.85, 0.95,
                                        1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 0.95, 0.85, 0.65, 0.45, 0.32]},
    "hostel": {"weekend": 1.00, "shape": [0.35, 0.30, 0.28, 0.28, 0.32, 0.55, 0.85, 1.00, 0.85, 0.55, 0.45, 0.50,
                                          0.65, 0.60, 0.45, 0.45, 0.55, 0.75, 0.95, 1.00, 1.00, 0.90, 0.65, 0.45]},
    "office": {"weekend": 0.20, "shape": [0.20, 0.20, 0.20, 0.20, 0.20, 0.22, 0.30, 0.50, 0.80, 1.00, 1.00, 1.00,
                                          0.90, 0.95, 1.00, 1.00, 0.95, 0.80, 0.50, 0.30, 0.25, 0.22, 0.20, 0.20]},
    "other": {"weekend": 0.90, "shape": [0.45, 0.42, 0.40, 0.40, 0.42, 0.50, 0.65, 0.80, 0.90, 0.95, 0.95, 0.95,
                                         0.90, 0.92, 0.95, 0.95, 0.95, 0.95, 0.90, 0.80, 0.70, 0.60, 0.52, 0.48]},
}


def _shape(index_local: pd.DatetimeIndex, p: dict) -> np.ndarray:
    base = np.array(p["shape"])[index_local.hour.to_numpy()]
    return base * np.where(index_local.dayofweek.to_numpy() >= 5, p["weekend"], 1.0)


def simulate_load(index: pd.DatetimeIndex, buyer_type: str, annual_demand_kwh: float,
                  seed: int = 0, tz: str = "Asia/Kolkata") -> pd.Series:
    """Hourly mean demand in kW on `index` (start-of-hour UTC). Scaled so a normal year sums to annual_demand_kwh."""
    p = PROFILES.get(buyer_type, PROFILES["other"])
    week = pd.date_range("2025-01-06", periods=168, freq="h", tz=tz)       # one reference week (Mon..Sun)
    mean_shape = _shape(week, p).mean()
    local = index.tz_convert(tz)
    kw = annual_demand_kwh / 8760.0 * _shape(local, p) / mean_shape
    # noise depends only on (seed, calendar day, hour): the same hour always gets the same value, whatever window is simulated
    days = index.normalize()
    hours = index.hour.to_numpy()
    noise = np.ones(len(index))
    for day in days.unique():
        factors = np.random.default_rng([int(seed) & 0xFFFFFFFF, day.toordinal()]).lognormal(0.0, 0.05, 24)
        sel = np.where(days == day)[0]
        noise[sel] = factors[hours[sel]]
    return pd.Series(kw * noise, index=index, name="load_kw")
