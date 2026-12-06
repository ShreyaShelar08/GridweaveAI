"""Local SQLite ledger owned by the ML pipeline (energy assignment + forecasts + billing runs)."""
from __future__ import annotations

import os
import sqlite3

import pandas as pd

from ..config import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS allocations(
  contract_id INTEGER, plant_id INTEGER, buyer_id INTEGER, ts TEXT,
  generated_kwh REAL, delivered_kwh REAL, shortfall_kwh REAL,
  PRIMARY KEY(contract_id, ts));
CREATE TABLE IF NOT EXISTS forecasts(
  plant_id INTEGER, issued_at TEXT, ts TEXT, kw_p10 REAL, kw_p50 REAL, kw_p90 REAL,
  PRIMARY KEY(plant_id, issued_at, ts));
CREATE TABLE IF NOT EXISTS weather(
  plant_id INTEGER, ts TEXT, ghi REAL, dni REAL, dhi REAL, temp_air REAL, wind_speed REAL, cloud_cover REAL,
  PRIMARY KEY(plant_id, ts));
CREATE TABLE IF NOT EXISTS billing_runs(
  run_at TEXT, contract_id INTEGER, period_start TEXT, period_end TEXT, kwh REAL, subtotal REAL, tax REAL, total REAL,
  backend_invoice_id INTEGER, status TEXT, note TEXT);
"""


class Store:
    def __init__(self, path: str | None = None):
        self.path = path or os.path.join(get_settings().data_dir, "gridweave_ml.sqlite")
        if self.path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.executescript(SCHEMA)

    # -- weather cache: past weather is downloaded ONCE and then reused, so a re-run reproduces identical numbers ---------
    def get_weather(self, plant_id: int, idx: pd.DatetimeIndex) -> pd.DataFrame:
        cols = ["ghi", "dni", "dhi", "temp_air", "wind_speed", "cloud_cover"]
        if len(idx) == 0:
            return pd.DataFrame({c: pd.Series(dtype="float64") for c in cols}, index=pd.DatetimeIndex([], tz="UTC", name="ts"))
        df = pd.read_sql_query(f"SELECT ts, {', '.join(cols)} FROM weather WHERE plant_id=? AND ts>=? AND ts<=? ORDER BY ts",
                               self.db, params=(plant_id, idx.min().isoformat(), idx.max().isoformat()))
        out = df.drop(columns="ts")
        out.index = pd.DatetimeIndex(pd.to_datetime(df["ts"], utc=True), name="ts")
        return out.loc[out.index.isin(idx)]

    def save_weather(self, plant_id: int, df: pd.DataFrame) -> None:
        rows = [(plant_id, ts.isoformat(), float(r.ghi), float(r.dni), float(r.dhi), float(r.temp_air), float(r.wind_speed), float(r.cloud_cover))
                for ts, r in df.iterrows()]
        self.db.executemany("INSERT OR REPLACE INTO weather VALUES (?,?,?,?,?,?,?,?)", rows)
        self.db.commit()

    def save_allocations(self, contract_id: int, plant_id: int, buyer_id: int, df: pd.DataFrame) -> int:
        rows = [(contract_id, plant_id, buyer_id, ts.isoformat(), float(r["generated"]), float(r[f"delivered_{contract_id}"]),
                 float(r[f"shortfall_{contract_id}"])) for ts, r in df.iterrows()]
        self.db.executemany("INSERT OR REPLACE INTO allocations VALUES (?,?,?,?,?,?,?)", rows)
        self.db.commit()
        return len(rows)

    def delivered_series(self, contract_id: int) -> pd.Series:
        df = pd.read_sql_query("SELECT ts, delivered_kwh FROM allocations WHERE contract_id=? ORDER BY ts", self.db, params=(contract_id,))
        if df.empty:
            return pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
        return pd.Series(df["delivered_kwh"].to_numpy(), index=pd.DatetimeIndex(pd.to_datetime(df["ts"], utc=True)))

    def last_allocated(self, contract_id: int):
        r = self.db.execute("SELECT MAX(ts) FROM allocations WHERE contract_id=?", (contract_id,)).fetchone()[0]
        return pd.Timestamp(r) if r else None

    def save_forecast(self, plant_id: int, issued_at, fc: pd.DataFrame) -> None:
        rows = [(plant_id, issued_at.isoformat(), ts.isoformat(), float(r.kw_p10), float(r.kw_p50), float(r.kw_p90)) for ts, r in fc.iterrows()]
        self.db.executemany("INSERT OR REPLACE INTO forecasts VALUES (?,?,?,?,?,?)", rows)
        self.db.commit()

    def log_billing(self, run_at, draft, backend_invoice_id, status, note="") -> None:
        self.db.execute("INSERT INTO billing_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (run_at.isoformat(), draft.contract_id, str(draft.period_start), str(draft.period_end), float(draft.kwh_billed),
                         float(draft.subtotal), float(draft.tax_amount), float(draft.total), backend_invoice_id, status, note))
        self.db.commit()

    def billing_history(self) -> pd.DataFrame:
        return pd.read_sql_query("SELECT * FROM billing_runs ORDER BY run_at DESC", self.db)
