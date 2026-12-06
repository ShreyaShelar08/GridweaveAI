import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pvlib.location import Location
from sklearn.metrics import mean_squared_error
import lightgbm as lgb

TZ = "Asia/Kolkata"
HOLD_OUT_CITY = "Nagpur"

hist = pd.read_csv("data/raw/history_maharashtra.csv", index_col=0)
hist.index = pd.to_datetime(hist.index, utc=True).tz_convert(TZ)
prev = pd.read_csv("data/raw/prevruns_maharashtra.csv", index_col=0)
prev.index = pd.to_datetime(prev.index, utc=True).tz_convert(TZ)

def build(df, fc, lat, lon, city):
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
    for c in ["fc_ghi", "fc_cloud", "fc_temp", "fc_rh"]:     # forecasts made 24 h earlier
        df[c] = fc[c]
    df["fc_kt"] = (df["fc_ghi"] / df["ghi_cs"]).where(df["kt"].notna()).clip(0, 1.5)
    df["lat"], df["lon"], df["city"] = lat, lon, city
    return df

parts = []
for city, g in hist.groupby("city"):
    p = prev[prev["city"] == city].drop(columns="city")
    parts.append(build(g.drop(columns=["city", "lat", "lon"]), p,
                       g["lat"].iloc[0], g["lon"].iloc[0], city))
data = pd.concat(parts)

FEAT_A = ["hour_sin", "hour_cos", "doy_sin", "doy_cos", "kt_lag24", "kt_lag48",
          "kt_lag72", "kt_lag_mean", "kt_prev_day", "lat", "lon"]
FEAT_C = FEAT_A + ["fc_kt", "fc_cloud", "fc_temp", "fc_rh"]       # REAL day-ahead forecasts
FEAT_UP = FEAT_A + ["cloud_cover", "temp_air"]                    # observed weather (upper bound)
data = data.dropna(subset=FEAT_C + FEAT_UP + ["kt", "ghi", "fc_ghi"])
data = data[data["ghi_cs"] > 0]
print("Rows with forecasts available:", len(data),
      "| from", data.index.min().date(), "to", data.index.max().date(), "\n")

def fit(frame, features):
    m = lgb.LGBMRegressor(n_estimators=400, learning_rate=0.03, num_leaves=31,
                          min_child_samples=30, subsample=0.8, subsample_freq=1,
                          colsample_bytree=0.8, random_state=42, verbose=-1)
    return m.fit(frame[features], frame["kt"])

def to_ghi(kt, frame):
    return np.clip(kt, 0, 1.2) * frame["ghi_cs"].values

def rmse(y, p):
    return mean_squared_error(y, p) ** 0.5

METHODS = [("Persistence", "p_pers"), ("Climatology", "p_clim"), ("Raw NWP forecast", "p_nwp"),
           ("ML-A (history only)", "p_A"), ("ML-C (history + NWP)", "p_C"),
           ("Upper bound (observed wx)", "p_UP")]

def evaluate(label, t0, t1, unseen_test=False):
    ts = pd.Timestamp(t0, tz=TZ); te = pd.Timestamp(t1, tz=TZ) + pd.Timedelta(days=1)
    train = data[data.index < ts]
    test = data[(data.index >= ts) & (data.index < te)].copy()
    print("=" * 70)
    print(f"{label}: test {t0} to {t1} | train rows {len(train)} | test rows {len(test)}")
    clim = train.groupby(["city", train.index.month, train.index.hour])["kt"].mean()
    keys = zip(test["city"], test.index.month, test.index.hour)
    kt_clim = np.array([clim.get(k, train["kt"].mean()) for k in keys])
    test["p_pers"] = to_ghi(test["kt_lag24"].values, test)
    test["p_clim"] = to_ghi(kt_clim, test)
    test["p_nwp"] = test["fc_ghi"].clip(lower=0)
    test["p_A"] = to_ghi(fit(train, FEAT_A).predict(test[FEAT_A]), test)
    test["p_C"] = to_ghi(fit(train, FEAT_C).predict(test[FEAT_C]), test)
    test["p_UP"] = to_ghi(fit(train, FEAT_UP).predict(test[FEAT_UP]), test)

    res = {n: rmse(test["ghi"], test[c]) for n, c in METHODS}
    print("\nOverall RMSE (W/m2), all cities:")
    for n, v in res.items():
        print(f"  {n:28s} {v:7.1f}")
    print(f"\nML-C skill vs persistence: {1 - res['ML-C (history + NWP)'] / res['Persistence']:.1%}"
          f" | vs raw NWP: {1 - res['ML-C (history + NWP)'] / res['Raw NWP forecast']:.1%}")

    rows = []
    for city, g in test.groupby("city"):
        m = g["ghi"].mean()
        rows.append({"city": city, **{n: rmse(g["ghi"], g[c]) / m for n, c in METHODS
                                      if n in ("Persistence", "Raw NWP forecast",
                                               "ML-A (history only)", "ML-C (history + NWP)")}})
    print("\nnRMSE per city (lower is better):")
    print(pd.DataFrame(rows).set_index("city").round(3).to_string())

    if unseen_test:
        tr2 = train[train["city"] != HOLD_OUT_CITY]
        te2 = test[test["city"] == HOLD_OUT_CITY]
        p = to_ghi(fit(tr2, FEAT_C).predict(te2[FEAT_C]), te2)
        print(f"\nUnseen city {HOLD_OUT_CITY} (ML-C): nRMSE = {rmse(te2['ghi'], p) / te2['ghi'].mean():.3f}"
              f" | raw NWP there: {rmse(te2['ghi'], te2['p_nwp']) / te2['ghi'].mean():.3f}"
              f" | persistence: {rmse(te2['ghi'], te2['p_pers']) / te2['ghi'].mean():.3f}")
    print()
    return res

r1 = evaluate("WINDOW 1 (monsoon)", "2026-06-03", "2026-08-31", unseen_test=True)
r2 = evaluate("WINDOW 2 (dry season)", "2025-12-01", "2026-02-28")

fig, ax = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
for a, (title, r) in zip(ax, [("Monsoon (Jun-Aug 2026)", r1), ("Dry season (Dec 2025-Feb 2026)", r2)]):
    a.bar(range(len(r)), list(r.values()),
          color=["#1f77b4", "#ff7f0e", "#7f7f7f", "#2ca02c", "#9467bd", "#d62728"])
    a.set_xticks(range(len(r))); a.set_xticklabels([k.replace(" (", "\n(") for k in r], fontsize=8, rotation=20)
    a.set_title(title); a.set_ylabel("RMSE (W/m2)")
plt.suptitle("Day-ahead irradiance forecast error, 7 Maharashtra cities")
plt.tight_layout(); plt.savefig("outputs/day4_results.png", dpi=120)
print("Saved outputs/day4_results.png")