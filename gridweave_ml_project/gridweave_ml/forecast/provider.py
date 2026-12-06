"""Where the weather FORECAST for a plant comes from.

Default: Open-Meteo's forecast.
AUTOMATIC: after `python -m gridweave_ml.cli train-irradiance ...` has saved ml_data/irradiance_model.joblib, that model
(your LightGBM day-ahead model, see irradiance.py) is used with no further setup.

With a DIFFERENT irradiance function: set the environment variable (or .env line)

    GW_IRRADIANCE_MODEL=my_irradiance:predict_ghi

where `my_irradiance.py` is a Python file (in the project folder, or in the folder named by GW_IRRADIANCE_PATH) that defines

    def predict_ghi(lat: float, lon: float, hours: int) -> pandas.Series
        '''GHI in W/m2 (mean of each hour). Index = tz-aware UTC timestamp of the START of each hour,
        covering the next `hours` hours from the current hour.'''

Temperature, wind and cloud cover still come from Open-Meteo, and DNI/DHI are derived from your GHI.
If your model raises an error the raw Open-Meteo forecast is used, so the app never breaks.
"""
from __future__ import annotations

import importlib
import logging
import os
import sys

import pandas as pd

from ..config import get_settings
from ..data import weather as wx

log = logging.getLogger("gridweave_ml")


def _load_callable(spec: str):
    module_name, _, func_name = spec.partition(":")
    extra = os.environ.get("GW_IRRADIANCE_PATH")
    for folder in filter(None, [extra, os.getcwd()]):
        if folder not in sys.path:
            sys.path.insert(0, folder)
    return getattr(importlib.import_module(module_name), func_name or "predict_ghi")


def get_weather_forecast(spec, hours: int) -> pd.DataFrame:
    get_settings()                                                  # makes sure a .env in the current folder is loaded
    base = wx.fetch_forecast(spec.lat, spec.lon, hours=hours)
    custom = os.environ.get("GW_IRRADIANCE_MODEL", "").strip()
    if not custom:
        from . import irradiance                                    # a trained irradiance model is used automatically
        if irradiance.model_file().exists():
            custom = "gridweave_ml.forecast.irradiance:predict_ghi"
    if not custom:
        return base
    try:
        ghi = pd.Series(_load_callable(custom)(spec.lat, spec.lon, hours), dtype="float64")
        if not isinstance(ghi.index, pd.DatetimeIndex):
            raise ValueError("predict_ghi must return a Series indexed by timestamps")
        ghi.index = ghi.index.tz_localize("UTC") if ghi.index.tz is None else ghi.index.tz_convert("UTC")
        ghi = ghi.reindex(base.index).fillna(base["ghi"])          # hours your model does not cover keep Open-Meteo's value
        return wx.weather_from_ghi(ghi, spec.lat, spec.lon, temp_air=base["temp_air"], wind_speed=base["wind_speed"],
                                   cloud_cover=base["cloud_cover"])
    except Exception as e:                                          # noqa: BLE001
        log.warning("custom irradiance model %s failed (%s): using the Open-Meteo forecast instead", custom, e)
        return base
