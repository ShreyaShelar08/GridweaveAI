"""Shreya's day-ahead irradiance model (LightGBM, ML-C in forecast_day4.py) as a servable function.

The model predicts the CLEAR-SKY INDEX  kt = GHI / clear-sky GHI  for one hour from
  history : kt 24, 48 and 72 h earlier (+ their mean), mean kt of the previous day, hour / day-of-year, lat, lon
  weather : the NWP forecast for that hour (fc_kt, fc_cloud, fc_temp, fc_rh)
and GHI = kt x clear-sky GHI.

TRAINING features are built exactly as in forecast_day4.py (build_city_frame is a copy of her build()).
SERVING features are built by serving_features() from one live Open-Meteo call; tests/test_irradiance.py proves
that both give identical numbers for the same hour.

HORIZON: the lag features need observations 24 h before the target hour, so the model covers the NEXT ~24 HOURS.
Later hours, low-sun hours (elevation <= 10 deg, where the model was never trained) and any hour with a missing
feature use the raw Open-Meteo GHI forecast instead.

TIME LABELS: Open-Meteo labels radiation with the END of the hour; the model is trained and served on those native
labels. The returned Series is converted to the package convention (index = START of the hour, UTC).
"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import requests
from pvlib.location import Location

log = logging.getLogger("gridweave_ml")

TZ = "Asia/Kolkata"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OM_URL = "https://api.open-meteo.com/v1/forecast"

FEAT_A = ["hour_sin", "hour_cos", "doy_sin", "doy_cos", "kt_lag24", "kt_lag48",
          "kt_lag72", "kt_lag_mean", "kt_prev_day", "lat", "lon"]
FEAT_C = FEAT_A + ["fc_kt", "fc_cloud", "fc_temp", "fc_rh"]


def model_file() -> Path:
    return Path(os.environ.get("GW_IRRADIANCE_MODEL_FILE") or PROJECT_ROOT / "ml_data" / "irradiance_model.joblib")


# ----------------------------------------------------------------------------------------------------- training
def build_city_frame(df: pd.DataFrame, fc: pd.DataFrame, lat: float, lon: float, city: str) -> pd.DataFrame:
    """Copy of build() in forecast_day4.py (do not change without changing serving_features too)."""
    df = df[~df.index.duplicated()].asfreq("1h").copy()
    fc = fc[~fc.index.duplicated()].reindex(df.index)
    loc = Location(lat, lon, tz=TZ)
    df["ghi_cs"] = loc.get_clearsky(df.index)["ghi"]
    elev = loc.get_solarposition(df.index)["apparent_elevation"]
    df["kt"] = (df["ghi"] / df["ghi_cs"]).where(elev > 10).clip(0, 1.2)
    df["hour_sin"] = np.sin(2 * np.pi * df.index.hour / 24)
    df["hour_cos"] = np.cos(2 * np.pi * df.index.hour / 24)
    doy = df.index.dayofyear
    df["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    df["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    for k in (24, 48, 72):
        df[f"kt_lag{k}"] = df["kt"].shift(k)
    df["kt_lag_mean"] = df[["kt_lag24", "kt_lag48", "kt_lag72"]].mean(axis=1)
    daily = df["kt"].resample("D").mean()
    df["kt_prev_day"] = df.index.floor("D").map(daily.shift(1))
    for c in ["fc_ghi", "fc_cloud", "fc_temp", "fc_rh"]:          # forecasts made 24 h earlier
        df[c] = fc[c]
    df["fc_kt"] = (df["fc_ghi"] / df["ghi_cs"]).where(df["kt"].notna()).clip(0, 1.5)
    df["lat"], df["lon"], df["city"] = lat, lon, city
    return df


def load_training_data(hist_csv: str, prev_csv: str) -> pd.DataFrame:
    hist = pd.read_csv(hist_csv, index_col=0)
    hist.index = pd.to_datetime(hist.index, utc=True).tz_convert(TZ)
    prev = pd.read_csv(prev_csv, index_col=0)
    prev.index = pd.to_datetime(prev.index, utc=True).tz_convert(TZ)
    parts = []
    for city, g in hist.groupby("city"):
        p = prev[prev["city"] == city].drop(columns="city")
        parts.append(build_city_frame(g.drop(columns=["city", "lat", "lon"]), p, g["lat"].iloc[0], g["lon"].iloc[0], city))
    data = pd.concat(parts)
    need = FEAT_C + ["kt", "ghi", "fc_ghi"] + [c for c in ("cloud_cover", "temp_air") if c in data.columns]
    data = data.dropna(subset=need)
    return data[data["ghi_cs"] > 0]


def train_from_csv(hist_csv: str, prev_csv: str, out: str | None = None) -> dict:
    """Train ML-C on ALL available data (same hyper-parameters as forecast_day4.py) and save it."""
    import lightgbm as lgb
    data = load_training_data(hist_csv, prev_csv)
    model = lgb.LGBMRegressor(n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=30, subsample=0.8,
                              subsample_freq=1, colsample_bytree=0.8, random_state=42, verbose=-1)
    model.fit(data[FEAT_C], data["kt"])
    meta = {"rows": int(len(data)), "cities": sorted(data["city"].unique()), "from": str(data.index.min().date()),
            "to": str(data.index.max().date()), "trained_at": pd.Timestamp.now(tz="UTC").isoformat(), "features": FEAT_C}
    path = Path(out) if out else model_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": FEAT_C, "meta": meta}, path)
    meta["file"] = str(path)
    return meta


# ------------------------------------------------------------------------------------------------------ serving
def _now() -> pd.Timestamp:
    return pd.Timestamp.now(tz="UTC").floor("h")


def _open_meteo(lat: float, lon: float, hours: int) -> pd.DataFrame:
    """Past 4 days + forecast in ONE call. Columns ghi, cloud, temp, rh; index = Open-Meteo's native END-of-hour label (UTC)."""
    params = {"latitude": round(lat, 4), "longitude": round(lon, 4), "timezone": "UTC", "past_days": 4,
              "forecast_days": min(16, int(np.ceil((hours + 24) / 24)) + 1),
              "hourly": "shortwave_radiation,cloud_cover,temperature_2m,relative_humidity_2m"}
    last = None
    for attempt in range(3):
        try:
            r = requests.get(OM_URL, params=params, timeout=30)
            r.raise_for_status()
            h = r.json()["hourly"]
            idx = pd.DatetimeIndex(pd.to_datetime(h["time"], utc=True), name="ts")
            return pd.DataFrame({"ghi": h["shortwave_radiation"], "cloud": h["cloud_cover"], "temp": h["temperature_2m"],
                                 "rh": h["relative_humidity_2m"]}, index=idx).astype(float)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Open-Meteo request failed: {last}")


def serving_features(lat: float, lon: float, om: pd.DataFrame, labels: pd.DatetimeIndex, now: pd.Timestamp):
    """FEAT_C for the target hours `labels` (native END-of-hour labels, UTC) given weather data `om` and the current hour `now`.
    Hours that were not observed yet (label > now) count as missing, so the lags of far-future hours are NaN."""
    loc = Location(lat, lon, tz=TZ)
    seen = om.index[om.index <= now]
    cs_seen = loc.get_clearsky(seen)["ghi"]
    elev_seen = loc.get_solarposition(seen)["apparent_elevation"]
    kt = ((om.loc[seen, "ghi"] / cs_seen).where(elev_seen > 10).clip(0, 1.2)).reindex(om.index)

    cs = loc.get_clearsky(labels)["ghi"]
    elev = loc.get_solarposition(labels)["apparent_elevation"]
    local = labels.tz_convert(TZ)
    F = pd.DataFrame(index=labels)
    F["hour_sin"] = np.sin(2 * np.pi * local.hour / 24)
    F["hour_cos"] = np.cos(2 * np.pi * local.hour / 24)
    F["doy_sin"] = np.sin(2 * np.pi * local.dayofyear / 365.25)
    F["doy_cos"] = np.cos(2 * np.pi * local.dayofyear / 365.25)
    for k in (24, 48, 72):
        F[f"kt_lag{k}"] = kt.reindex(labels - pd.Timedelta(hours=k)).to_numpy()
    F["kt_lag_mean"] = F[["kt_lag24", "kt_lag48", "kt_lag72"]].mean(axis=1)
    daily = kt.groupby(kt.index.tz_convert(TZ).date).mean()                 # mean kt per IST calendar day (NaN skipped)
    F["kt_prev_day"] = [daily.get(d - pd.Timedelta(days=1).to_pytimedelta(), np.nan) for d in local.date]
    nwp = om["ghi"].reindex(labels)
    F["fc_kt"] = (nwp / cs).where(elev > 10).clip(0, 1.5).to_numpy()
    F["fc_cloud"] = om["cloud"].reindex(labels).to_numpy()
    F["fc_temp"] = om["temp"].reindex(labels).to_numpy()
    F["fc_rh"] = om["rh"].reindex(labels).to_numpy()
    F["lat"], F["lon"] = lat, lon
    return F, cs, elev


_bundle_cache: dict = {}


def _bundle():
    path = model_file()
    key = (str(path), path.stat().st_mtime)
    if key not in _bundle_cache:
        _bundle_cache.clear()
        _bundle_cache[key] = joblib.load(path)
    return _bundle_cache[key]


def predict_ghi(lat: float, lon: float, hours: int) -> pd.Series:
    """GHI (W/m2, mean of each hour) for the next `hours` hours. Index = START of each hour, UTC.
    First ~24 h from the trained model, the rest (and low-sun hours) from Open-Meteo's own forecast."""
    now = _now()
    om = _open_meteo(lat, lon, hours)
    starts = pd.date_range(now, periods=hours, freq="h")
    labels = starts + pd.Timedelta(hours=1)
    out = om["ghi"].reindex(labels).clip(lower=0).fillna(0.0)
    if not model_file().exists():
        log.warning("irradiance model file %s not found: using the raw Open-Meteo forecast (train it with: "
                    "python -m gridweave_ml.cli train-irradiance)", model_file())
    else:
        F, cs, elev = serving_features(lat, lon, om, labels, now)
        ok = F[FEAT_C].notna().all(axis=1) & (elev > 10) & (cs > 0)
        if ok.any():
            kt = _bundle()["model"].predict(F.loc[ok, FEAT_C])
            out.loc[ok] = np.clip(kt, 0, 1.2) * cs[ok].to_numpy()
    return pd.Series(out.to_numpy(), index=starts, name="ghi")
