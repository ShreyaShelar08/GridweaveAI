"""Feature engineering for the solar forecaster. Everything is normalised by plant capacity so ONE model
can learn from many plants and be used for a brand-new plant (cold start)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import get_settings
from ..pv.model import PlantSpec, clearsky_ghi, simulate_power

FEATURES = [
    "physics_cf", "poa_cf", "ghi", "dni", "dhi", "temp_air", "wind_speed", "cloud_cover",
    "clear_sky_index", "elevation", "azimuth_sin", "azimuth_cos",
    "hour_sin", "hour_cos", "doy_sin", "doy_cos",
]


def build_features(weather: pd.DataFrame, spec: PlantSpec) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (X, physics). `physics` is the output of the PV model run on this weather."""
    phys = simulate_power(weather, spec)
    cs = clearsky_ghi(weather.index, spec)
    local = weather.index.tz_convert(get_settings().timezone)
    hour = local.hour.to_numpy() + 0.5
    doy = local.dayofyear.to_numpy()
    X = pd.DataFrame(index=weather.index)
    X["physics_cf"] = phys["ac_kw"] / spec.capacity_kw
    X["poa_cf"] = phys["poa"] / 1000.0
    for c in ["ghi", "dni", "dhi", "temp_air", "wind_speed", "cloud_cover"]:
        X[c] = weather[c]
    X["clear_sky_index"] = np.where(cs > 20, (weather["ghi"] / cs).clip(0, 1.5), 0.0)
    X["elevation"] = phys["elevation"]
    X["azimuth_sin"] = np.sin(np.deg2rad(phys["azimuth"]))
    X["azimuth_cos"] = np.cos(np.deg2rad(phys["azimuth"]))
    X["hour_sin"] = np.sin(2 * np.pi * hour / 24)
    X["hour_cos"] = np.cos(2 * np.pi * hour / 24)
    X["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    X["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    return X[FEATURES], phys
