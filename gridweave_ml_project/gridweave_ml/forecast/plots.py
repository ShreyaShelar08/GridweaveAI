"""Figures for the report / paper (headless matplotlib)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402


def plot_forecast_week(preds: pd.DataFrame, path: str, days: int = 5) -> str:
    start = preds.index[len(preds) // 2].normalize()
    w = preds.loc[start: start + pd.Timedelta(days=days)]
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.fill_between(w.index, w["hybrid_p10"], w["hybrid_p90"], color="#299b78", alpha=0.18, label="Forecast p10-p90")
    ax.plot(w.index, w["hybrid_p50"], color="#187b59", lw=1.8, label="Hybrid forecast (p50)")
    ax.plot(w.index, w["physics"], color="#e6a23c", lw=1, ls="--", label="Physics only")
    ax.plot(w.index, w["actual_kw"], color="black", lw=1.2, label="Actual (meter)")
    ax.set_ylabel("AC power (kW)"); ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=4, frameon=False); ax.grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
    return path


def plot_metric_bars(table: pd.DataFrame, path: str) -> str:
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    table["nRMSE_%"].plot.bar(ax=ax, color=["#187b59", "#e6a23c", "#8a9992", "#b9c4be"])
    ax.set_ylabel("nRMSE (% of capacity)"); ax.set_xlabel(""); ax.grid(axis="y", alpha=0.25)
    plt.setp(ax.get_xticklabels(), rotation=15)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)
    return path
