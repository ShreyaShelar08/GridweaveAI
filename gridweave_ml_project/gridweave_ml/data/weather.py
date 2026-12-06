"""Weather + irradiance data.

CONVENTION USED EVERYWHERE IN THIS PACKAGE
  * every DataFrame is hourly, indexed by tz-aware UTC timestamps
  * the timestamp is the START of the hour
  * irradiance columns are the MEAN over that hour (W/m2)

Columns: ghi, dni, dhi (W/m2), temp_air (C), wind_speed (m/s), cloud_cover (0-100 %)

Open-Meteo labels radiation with the END of the hour it averages ("preceding hour"), so the client
shifts those columns back by one hour to follow the convention above.
"""
from __future__ import annotations

import math
import time
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pvlib
import requests

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HIST_FORECAST_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"

HOURLY_VARS = [
    "temperature_2m", "cloud_cover", "wind_speed_10m",
    "shortwave_radiation", "diffuse_radiation", "direct_normal_irradiance",
]
RENAME = {
    "temperature_2m": "temp_air", "cloud_cover": "cloud_cover", "wind_speed_10m": "wind_speed",
    "shortwave_radiation": "ghi", "diffuse_radiation": "dhi", "direct_normal_irradiance": "dni",
}
RADIATION = ["ghi", "dhi", "dni"]
COLUMNS = ["ghi", "dni", "dhi", "temp_air", "wind_speed", "cloud_cover"]


def parse_open_meteo(payload: dict) -> pd.DataFrame:
    """Turn an Open-Meteo JSON answer into the package's weather DataFrame."""
    h = payload["hourly"]
    idx = pd.DatetimeIndex(pd.to_datetime(h["time"], utc=True), name="ts")
    df = pd.DataFrame({RENAME[k]: pd.to_numeric(pd.Series(h[k], dtype="float64"), errors="coerce").to_numpy()
                       for k in HOURLY_VARS if k in h}, index=idx)
    df[RADIATION] = df[RADIATION].shift(-1)          # end-of-hour label -> start-of-hour label
    df = df.iloc[:-1]                                 # last row has no following label
    df[RADIATION] = df[RADIATION].fillna(0.0).clip(lower=0.0)
    for c in ["temp_air", "wind_speed", "cloud_cover"]:
        df[c] = df[c].ffill().bfill()
    return df[COLUMNS]


def _get(url: str, params: dict, session=None, retries: int = 3, timeout: int = 30) -> dict:
    s = session or requests
    last = None
    for attempt in range(retries):
        try:
            r = s.get(url, params=params, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # network hiccup or 5xx: wait and retry
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Open-Meteo request failed after {retries} attempts: {last}")


def _common(lat: float, lon: float) -> dict:
    return {"latitude": round(lat, 4), "longitude": round(lon, 4), "hourly": ",".join(HOURLY_VARS),
            "timezone": "UTC", "wind_speed_unit": "ms"}


def fetch_forecast(lat: float, lon: float, hours: int = 48, past_hours: int = 0, session=None) -> pd.DataFrame:
    """Weather FORECAST from the current hour for `hours` hours (Open-Meteo forecast API, up to 16 days)."""
    p = _common(lat, lon)
    p["forecast_days"] = min(16, max(1, math.ceil((hours + 24) / 24)))
    p["past_days"] = min(92, math.ceil(past_hours / 24)) if past_hours else 0
    df = parse_open_meteo(_get(FORECAST_URL, p, session))
    start = pd.Timestamp.now(tz="UTC").floor("h") - pd.Timedelta(hours=past_hours)
    return df.loc[start: start + pd.Timedelta(hours=hours + past_hours - 1)]


def fetch_archive(lat: float, lon: float, start: date, end: date, session=None) -> pd.DataFrame:
    """Reanalysis 'what actually happened' weather (ERA5 based). Has a few days delay."""
    p = _common(lat, lon)
    p.update(start_date=str(start), end_date=str(end))
    return parse_open_meteo(_get(ARCHIVE_URL, p, session))


ARCHIVE_LAG_DAYS = 7     # the archive (ERA5) is only complete a few days behind; newer days come from the forecast API


def fetch_actual(lat: float, lon: float, start: date, end: date, session=None, today: date | None = None) -> pd.DataFrame:
    """Best available "what really happened" weather for the days start..end (both inclusive, UTC dates).
    Older days come from the archive, the most recent days from the forecast API's `past_days` (model analysis),
    because the archive has not been filled in for them yet.
    """
    today = today or datetime.now(timezone.utc).date()
    cutoff = today - timedelta(days=ARCHIVE_LAG_DAYS)
    parts = []
    if start < cutoff:
        parts.append(fetch_archive(lat, lon, start, min(end, cutoff - timedelta(days=1)), session))
    if end >= cutoff:
        recent_start = max(start, cutoff)
        p = _common(lat, lon)
        p["past_days"] = min(92, (today - recent_start).days + 1)
        p["forecast_days"] = 1
        df = parse_open_meteo(_get(FORECAST_URL, p, session))
        lo = pd.Timestamp(recent_start, tz="UTC")
        hi = pd.Timestamp(end, tz="UTC") + pd.Timedelta(hours=23)
        parts.append(df.loc[lo:hi])
    out = pd.concat(parts)
    return out[~out.index.duplicated(keep="last")].sort_index()


def fetch_historical_forecast(lat: float, lon: float, start: date, end: date, session=None) -> pd.DataFrame:
    """What the weather model FORECAST back then. Use this (not the archive) as model INPUT when training,
    so that training sees realistic forecast errors."""
    p = _common(lat, lon)
    p.update(start_date=str(start), end_date=str(end))
    return parse_open_meteo(_get(HIST_FORECAST_URL, p, session))


# ----------------------------------------------------------------------------------------------
# Synthetic weather (offline demos, tests, simulators). NOT real data.
# ----------------------------------------------------------------------------------------------
def _decompose(ghi: pd.Series, lat: float, lon: float) -> pd.DataFrame:
    mid = ghi.index + pd.Timedelta(minutes=30)
    sp = pvlib.solarposition.get_solarposition(mid, lat, lon)
    er = pvlib.irradiance.erbs(ghi.to_numpy(), sp["zenith"].to_numpy(), mid.dayofyear.to_numpy())
    out = pd.DataFrame({"ghi": ghi.to_numpy(), "dni": np.asarray(er["dni"]), "dhi": np.asarray(er["dhi"])}, index=ghi.index)
    return out.fillna(0.0).clip(lower=0.0)


def synthetic_weather(lat: float, lon: float, start: str, end: str, seed: int = 0) -> pd.DataFrame:
    """Plausible Indian-climate weather: clear-sky irradiance x a cloud process that is cloudier in the
    monsoon (Jun-Sep), with day-to-day persistence (Markov chain) and hourly variation."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, end, freq="h", tz="UTC", inclusive="left", name="ts")
    mid = idx + pd.Timedelta(minutes=30)
    cs = pvlib.location.Location(lat, lon).get_clearsky(mid, model="ineichen")
    cs.index = idx

    days = pd.date_range(idx[0].normalize(), idx[-1].normalize(), freq="D")
    state, daily = 0, []
    for d in days:
        monsoon = d.month in (6, 7, 8, 9)
        p_stay = 0.7
        if rng.random() > p_stay:
            state = rng.choice([0, 1, 2], p=[0.15, 0.30, 0.55] if monsoon else [0.60, 0.30, 0.10])
        daily.append({0: 0.12, 1: 0.45, 2: 0.82}[state])
    daily = pd.Series(daily, index=days)
    base = daily.reindex(idx.normalize()).to_numpy()
    noise = np.zeros(len(idx))
    for i in range(1, len(idx)):                       # hourly AR(1) cloud wobble
        noise[i] = 0.8 * noise[i - 1] + rng.normal(0, 0.07)
    cloud = np.clip(base + noise, 0.0, 1.0)
    kt = 1.0 - 0.75 * cloud ** 3.4                     # Kasten-Czeplak
    ghi = cs["ghi"] * kt
    out = _decompose(ghi, lat, lon)
    hour_local = (idx + pd.Timedelta(hours=5.5)).hour.to_numpy()
    out["temp_air"] = 27 + 6 * np.sin((hour_local - 9) / 24 * 2 * np.pi) - 4 * cloud + rng.normal(0, 0.8, len(idx))
    out["wind_speed"] = np.clip(rng.lognormal(0.6, 0.45, len(idx)), 0.2, 15)
    out["cloud_cover"] = np.clip(cloud * 100, 0, 100)
    return out[COLUMNS]


def perturb_forecast(actual: pd.DataFrame, lat: float, lon: float, seed: int = 1, sigma: float = 0.18) -> pd.DataFrame:
    """Turn 'actual' synthetic weather into a plausible weather-model FORECAST (adds correlated cloud error)."""
    rng = np.random.default_rng(seed)
    n = len(actual)
    eps = np.zeros(n)
    for i in range(1, n):
        eps[i] = 0.9 * eps[i - 1] + rng.normal(0, sigma * 0.45)
    mid = actual.index + pd.Timedelta(minutes=30)
    cs = pvlib.location.Location(lat, lon).get_clearsky(mid, model="ineichen")["ghi"].to_numpy()
    ghi = np.clip(actual["ghi"].to_numpy() * np.exp(eps), 0, cs * 1.02)
    fc = _decompose(pd.Series(ghi, index=actual.index), lat, lon)
    fc["temp_air"] = actual["temp_air"].to_numpy() + rng.normal(0, 1.0, n)
    fc["wind_speed"] = np.clip(actual["wind_speed"].to_numpy() + rng.normal(0, 0.6, n), 0.1, 20)
    fc["cloud_cover"] = np.clip(actual["cloud_cover"].to_numpy() - eps * 60, 0, 100)
    return fc[COLUMNS]


def weather_from_ghi(ghi: pd.Series, lat: float, lon: float, temp_air: pd.Series | None = None,
                     wind_speed: pd.Series | None = None, cloud_cover: pd.Series | None = None) -> pd.DataFrame:
    """Turn a GHI-only forecast (e.g. your LightGBM irradiance model, W/m2, hourly mean, index = start of hour UTC)
    into the full weather frame the PV model needs.

    DNI and DHI are derived from GHI with the Erbs decomposition. If you have forecast temperature / wind / cloud
    cover (Open-Meteo gives them) pass them in; otherwise neutral defaults are used (28 C, 2 m/s, and a cloud cover
    estimated from the clear-sky index).
    """
    ghi = ghi.astype(float).clip(lower=0.0)
    out = _decompose(ghi, lat, lon)
    if cloud_cover is None:
        cs = pvlib.location.Location(lat, lon).get_clearsky(ghi.index + pd.Timedelta(minutes=30), model="ineichen")["ghi"].to_numpy()
        kt = np.where(cs > 20, np.clip(ghi.to_numpy() / np.maximum(cs, 1.0), 0, 1), 1.0)
        cloud_cover = pd.Series(np.clip((1 - kt) * 100, 0, 100), index=ghi.index)
    out["temp_air"] = 28.0 if temp_air is None else temp_air.reindex(ghi.index).ffill().bfill().to_numpy()
    out["wind_speed"] = 2.0 if wind_speed is None else wind_speed.reindex(ghi.index).ffill().bfill().to_numpy()
    out["cloud_cover"] = cloud_cover.reindex(ghi.index).ffill().bfill().to_numpy()
    return out[COLUMNS]
