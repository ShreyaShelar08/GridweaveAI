"""PV physics model: weather -> AC power of a plant (kW).

Chain: solar position -> plane-of-array irradiance (Hay-Davies transposition) -> cell temperature (SAPM)
       -> DC power (PVWatts, temperature derated) -> system losses -> inverter (PVWatts, with clipping).

`capacity_kw` is treated as the DC nameplate (kWp). The backend's PlantCreate has no tilt/azimuth fields,
so by default tilt = |latitude| and azimuth = 180 (south) for sites in the northern hemisphere.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
import pvlib

from ..config import get_settings


@dataclass(frozen=True)
class PlantSpec:
    plant_id: int
    lat: float
    lon: float
    capacity_kw: float
    tilt: float | None = None
    azimuth: float = 180.0
    dc_ac_ratio: float | None = None
    system_loss: float | None = None
    gamma_pdc: float = -0.0040           # power temperature coefficient per degC (crystalline silicon)
    altitude: float = 0.0

    @property
    def tilt_deg(self) -> float:
        return float(abs(self.lat)) if self.tilt is None else float(self.tilt)

    @property
    def ac_limit_kw(self) -> float:
        return self.capacity_kw / (self.dc_ac_ratio or get_settings().dc_ac_ratio)

    @classmethod
    def from_api(cls, plant: dict) -> "PlantSpec":
        """Build from the backend's PlantOut JSON (id, latitude, longitude, capacity_kw)."""
        return cls(plant_id=int(plant["id"]), lat=float(plant["latitude"]), lon=float(plant["longitude"]),
                   capacity_kw=float(plant["capacity_kw"]))

    def with_(self, **kw) -> "PlantSpec":
        return replace(self, **kw)


_SAPM = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["sapm"]["open_rack_glass_glass"]


def solar_geometry(index: pd.DatetimeIndex, spec: PlantSpec) -> pd.DataFrame:
    """Sun position at the MIDDLE of each hour (index = start of hour)."""
    sp = pvlib.solarposition.get_solarposition(index + pd.Timedelta(minutes=30), spec.lat, spec.lon, spec.altitude)
    return pd.DataFrame({"zenith": sp["apparent_zenith"].to_numpy(), "elevation": sp["apparent_elevation"].to_numpy(),
                         "azimuth": sp["azimuth"].to_numpy()}, index=index)


def clearsky_ghi(index: pd.DatetimeIndex, spec: PlantSpec) -> pd.Series:
    cs = pvlib.location.Location(spec.lat, spec.lon, altitude=spec.altitude).get_clearsky(
        index + pd.Timedelta(minutes=30), model="ineichen")
    return pd.Series(cs["ghi"].to_numpy(), index=index, name="clearsky_ghi")


def simulate_power(weather: pd.DataFrame, spec: PlantSpec) -> pd.DataFrame:
    """Return DataFrame[ac_kw, poa, cell_temp, elevation, azimuth] on the weather index."""
    idx = weather.index
    geo = solar_geometry(idx, spec)
    mid = idx + pd.Timedelta(minutes=30)
    dni_extra = pvlib.irradiance.get_extra_radiation(mid).to_numpy()
    poa = pvlib.irradiance.get_total_irradiance(
        spec.tilt_deg, spec.azimuth, geo["zenith"].to_numpy(), geo["azimuth"].to_numpy(),
        weather["dni"].to_numpy(), weather["ghi"].to_numpy(), weather["dhi"].to_numpy(),
        dni_extra=dni_extra, model="haydavies")
    poa_global = np.nan_to_num(np.asarray(poa["poa_global"]), nan=0.0).clip(min=0.0)
    cell = pvlib.temperature.sapm_cell(poa_global, weather["temp_air"].to_numpy(), weather["wind_speed"].to_numpy(),
                                       a=_SAPM["a"], b=_SAPM["b"], deltaT=_SAPM["deltaT"])
    dc = pvlib.pvsystem.pvwatts_dc(poa_global, cell, pdc0=spec.capacity_kw, gamma_pdc=spec.gamma_pdc)
    loss = get_settings().system_loss if spec.system_loss is None else spec.system_loss
    dc = np.asarray(dc) * (1.0 - loss)
    ratio = spec.dc_ac_ratio or get_settings().dc_ac_ratio
    ac = pvlib.inverter.pvwatts(dc, pdc0=spec.capacity_kw / ratio, eta_inv_nom=0.96)
    ac = np.nan_to_num(np.asarray(ac), nan=0.0).clip(min=0.0)
    ac[geo["elevation"].to_numpy() <= 0] = 0.0
    return pd.DataFrame({"ac_kw": ac, "poa": poa_global, "cell_temp": np.asarray(cell),
                         "elevation": geo["elevation"].to_numpy(), "azimuth": geo["azimuth"].to_numpy()}, index=idx)
