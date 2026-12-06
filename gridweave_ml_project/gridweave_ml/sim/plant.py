"""Plant simulator = stand-in for real inverter/meter data until real devices are connected.

The 'real' plant deliberately differs from the model's assumptions (slightly different tilt/azimuth,
morning shading, soiling that builds up between cleanings, random outages, meter noise). This gives the
ML residual model something real to learn, like it would with measured data.

DETERMINISM: every random effect depends only on (seed, plant_id, calendar day, hour of day), never on the
window that is simulated. Simulating Nov 1-30 today and Oct 15-Dec 4 tomorrow gives identical values for the
same hours, so re-running the pipeline can never produce readings that disagree with ones already stored.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..pv.model import PlantSpec, simulate_power

CLEANING_CYCLE_DAYS = 45      # panels are cleaned every 45 days: soiling grows 0.15 %/day up to 8 % then resets


def _day_effects(seed: int, plant_id: int, day: pd.Timestamp, noise: float, outage_rate: float) -> tuple[np.ndarray, np.ndarray]:
    """24 noise factors and a 24-hour outage mask for one UTC calendar day."""
    rng = np.random.default_rng([seed & 0xFFFFFFFF, int(plant_id), day.toordinal()])
    factors = rng.normal(1.0, noise, 24)
    outage = np.zeros(24, dtype=bool)
    h = 0
    while h < 24:                                              # outages last 1-6 hours (cut at midnight)
        if rng.random() < outage_rate:
            outage[h: h + int(rng.integers(1, 7))] = True
            h += 6
        h += 1
    return factors, outage


def simulate_meter(weather_actual: pd.DataFrame, spec: PlantSpec, seed: int = 0, noise: float = 0.03,
                   outage_rate: float = 0.002, shading: bool = True) -> pd.DataFrame:
    """Return DataFrame[kw, outage] = what the plant meter would measure (hourly mean kW)."""
    idx = weather_actual.index
    truth_spec = spec.with_(tilt=spec.tilt_deg - 3.0, azimuth=spec.azimuth + 8.0, system_loss=0.17)
    sim = simulate_power(weather_actual, truth_spec)
    kw = sim["ac_kw"].to_numpy().copy()

    if shading:                                                  # obstruction to the east in the early morning
        mask = (sim["azimuth"].to_numpy() < 100) & (sim["elevation"].to_numpy() < 28)
        kw[mask] *= 0.70

    days = idx.normalize()
    ordinals = np.array([d.toordinal() for d in days])
    soil = np.minimum(0.08, 0.0015 * ((ordinals + 7 * int(spec.plant_id)) % CLEANING_CYCLE_DAYS))
    kw *= 1.0 - soil

    out = np.zeros(len(idx), dtype=bool)
    hours = idx.hour.to_numpy()
    for day in days.unique():
        factors, outage = _day_effects(seed, spec.plant_id, day, noise, outage_rate)
        sel = np.where(days == day)[0]
        kw[sel] *= factors[hours[sel]]
        out[sel] = outage[hours[sel]]
    kw[out] = 0.0
    kw = np.clip(kw, 0.0, spec.ac_limit_kw)
    return pd.DataFrame({"kw": kw, "outage": out}, index=idx)
