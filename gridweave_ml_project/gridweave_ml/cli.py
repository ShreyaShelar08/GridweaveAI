"""Command line:  python -m gridweave_ml.cli <command>

  train-demo [--out DIR]       train + evaluate the forecaster on SYNTHETIC data, save model and figures
  fetch-weather --lat --lon    smoke-test the live Open-Meteo connection (needs internet)
  daily   [--offline]          nightly job (weather -> readings -> assignment -> forecast)
  billing [--month YYYY-MM] [--draft-only]   monthly billing run + reconciliation
  train-irradiance --hist CSV --prev CSV [--out FILE]   train and save your LightGBM irradiance model (ML-C)
  serve   [--port 8100]        start the ML HTTP service
"""
from __future__ import annotations

import argparse
import json
import logging
import os
from datetime import date

import pandas as pd

from .config import get_settings


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gridweave_ml")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train-demo"); t.add_argument("--out", default=None)
    f = sub.add_parser("fetch-weather"); f.add_argument("--lat", type=float, default=19.9975); f.add_argument("--lon", type=float, default=73.7898)
    d = sub.add_parser("daily"); d.add_argument("--offline", action="store_true"); d.add_argument("--days-back", type=int, default=1)
    b = sub.add_parser("billing"); b.add_argument("--month", default=None); b.add_argument("--draft-only", action="store_true"); b.add_argument("--offline", action="store_true")
    ti = sub.add_parser("train-irradiance")
    ti.add_argument("--hist", required=True); ti.add_argument("--prev", required=True); ti.add_argument("--out", default=None)
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8100)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    out_dir = getattr(a, "out", None) or get_settings().data_dir
    os.makedirs(out_dir, exist_ok=True)

    if a.cmd == "train-demo":
        from .forecast.evaluate import backtest
        from .forecast.plots import plot_forecast_week, plot_metric_bars
        from .pv.model import PlantSpec
        specs = [PlantSpec(1, 19.9975, 73.7898, 500), PlantSpec(2, 18.52, 73.85, 120), PlantSpec(3, 19.88, 75.34, 1200), PlantSpec(4, 21.0, 75.56, 800)]
        r = backtest(specs, target=specs[0])
        r["model"].save(os.path.join(out_dir, "forecaster.joblib"))
        r["table"].to_csv(os.path.join(out_dir, "backtest_metrics.csv"))
        plot_forecast_week(r["predictions"], os.path.join(out_dir, "forecast_week.png"))
        plot_metric_bars(r["table"], os.path.join(out_dir, "metric_bars.png"))
        print(r["table"].to_string()); print("p10-p90 coverage:", round(r["coverage_p10_p90"], 3))
        print("NOTE: synthetic data. These numbers show the pipeline works, they are NOT results for the paper.")
    elif a.cmd == "train-irradiance":
        from .forecast.irradiance import train_from_csv
        meta = train_from_csv(a.hist, a.prev, a.out)
        print(json.dumps(meta, indent=2))
        print("Saved. The daily job and the /ml/forecast endpoint now use this model for the next ~24 hours.")
    elif a.cmd == "fetch-weather":
        from .data.weather import fetch_forecast
        df = fetch_forecast(a.lat, a.lon, hours=24)
        print(df.head(24).round(1).to_string())
    elif a.cmd in ("daily", "billing"):
        import requests
        st = get_settings()
        if not st.api_email or not st.api_password:
            raise SystemExit("Missing backend login. Put GW_API_EMAIL and GW_API_PASSWORD in a .env file in this folder "
                             "(copy .env.example) or set them in PowerShell:  $env:GW_API_EMAIL=\"you@example.com\"")
        from .forecast.models import SolarForecaster
        from .integration.api_client import GridWeaveClient
        from .integration.pipeline import Pipeline
        mp = os.path.join(get_settings().data_dir, "forecaster.joblib")
        model = SolarForecaster.load(mp) if os.path.exists(mp) else SolarForecaster()
        pipe = Pipeline(GridWeaveClient(), forecaster=model, offline=getattr(a, "offline", False))
        try:
            _run_job(a, pipe)
        except requests.exceptions.ConnectionError:
            raise SystemExit(f"Cannot reach the GridWeave backend at {st.api_base}.\n"
                             "Start it first (in the backend folder:  venv\\Scripts\\activate  then  uvicorn app.main:app --reload)\n"
                             f"and check that {st.api_base}/health opens in the browser.")
        except RuntimeError as e:
            raise SystemExit(f"Backend problem: {e}")
    elif a.cmd == "serve":
        import uvicorn
        uvicorn.run("gridweave_ml.service.app:app", host="0.0.0.0", port=a.port)


def _run_job(a, pipe):
    import pandas as pd
    if a.cmd == "daily":
        print(json.dumps(pipe.run_daily(days_back=a.days_back), indent=2, default=str))
    else:
        if True:
            period = None
            if a.month:
                y, m = map(int, a.month.split("-"))
                first = date(y, m, 1)
                last = (pd.Timestamp(first) + pd.offsets.MonthEnd(0)).date()
                period = (first, last)
            print(json.dumps(pipe.run_billing(period, call_backend=not a.draft_only), indent=2, default=str))


if __name__ == "__main__":
    main()
