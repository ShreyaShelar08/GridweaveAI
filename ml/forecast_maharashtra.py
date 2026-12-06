import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pvlib.location import Location
from sklearn.metrics import mean_squared_error
import lightgbm as lgb

TZ = "Asia/Kolkata"
HOLD_OUT_CITY = "Nagpur"       # used in the "never seen this city" test

raw = pd.read_csv("data/raw/history_maharashtra.csv", index_col=0)
raw.index = pd.to_datetime(raw.index, utc=True).tz_convert(TZ)

def build(df, lat, lon, city):
    """Add clear-sky index and features for ONE city."""
    df = df[~df.index.duplicated()].asfreq("1h").copy()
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
    df["lat"], df["lon"], df["city"] = lat, lon, city
    return df

parts = []
for city, g in raw.groupby("city"):
    parts.append(build(g.drop(columns=["city", "lat", "lon"]),
                       g["lat"].iloc[0], g["lon"].iloc[0], city))
data = pd.concat(parts)

FEAT_A = ["hour_sin", "hour_cos", "doy_sin", "doy_cos", "kt_lag24", "kt_lag48",
          "kt_lag72", "kt_lag_mean", "kt_prev_day", "lat", "lon"]
FEAT_B = FEAT_A + ["cloud_cover", "temp_air"]
data = data.dropna(subset=FEAT_B + ["kt", "ghi"])
data = data[data["ghi_cs"] > 0]

cut = data.index.max() - pd.Timedelta(days=90)
train, test = data[data.index <= cut], data[data.index > cut]
print(f"Cities: {sorted(data['city'].unique())}")
print(f"Train rows: {len(train)} | Test rows: {len(test)} | test starts {test.index.min().date()}\n")

def ghi_from_kt(kt, frame):
    return np.clip(kt, 0, 1.2) * frame["ghi_cs"].values

def fit(frame, features):
    m = lgb.LGBMRegressor(n_estimators=400, learning_rate=0.03, num_leaves=31,
                          min_child_samples=30, subsample=0.8, subsample_freq=1,
                          colsample_bytree=0.8, random_state=42, verbose=-1)
    return m.fit(frame[features], frame["kt"])

def rmse(y, p):
    return mean_squared_error(y, p) ** 0.5

# ----- Climatology baseline, per city -----
clim = train.groupby(["city", train.index.month, train.index.hour])["kt"].mean()
def clim_pred(frame):
    keys = zip(frame["city"], frame.index.month, frame.index.hour)
    return np.array([clim.get(k, train["kt"].mean()) for k in keys])

# ----- Test 1: one model for all cities, tested on the last 90 days -----
mA, mB = fit(train, FEAT_A), fit(train, FEAT_B)
test = test.copy()
test["p_pers"] = ghi_from_kt(test["kt_lag24"].values, test)
test["p_clim"] = ghi_from_kt(clim_pred(test), test)
test["p_A"] = ghi_from_kt(mA.predict(test[FEAT_A]), test)
test["p_B"] = ghi_from_kt(mB.predict(test[FEAT_B]), test)

rows = []
for city, g in test.groupby("city"):
    m = g["ghi"].mean()
    rows.append({"city": city, **{n: rmse(g["ghi"], g[c]) / m for n, c in
                 [("Persistence", "p_pers"), ("Climatology", "p_clim"),
                  ("ML-A", "p_A"), ("ML-B", "p_B")]}})
tab = pd.DataFrame(rows).set_index("city")
print("Test 1: nRMSE per city (lower is better), last 90 days")
print(tab.round(3).to_string())
print("\nAll cities together:")
for n, c in [("Persistence", "p_pers"), ("Climatology", "p_clim"), ("ML-A (history)", "p_A"),
             ("ML-B (history+weather)", "p_B")]:
    print(f"  {n:24s} RMSE = {rmse(test['ghi'], test[c]):6.1f} W/m2")

# ----- Test 2: a city the model has NEVER seen -----
tr2 = train[train["city"] != HOLD_OUT_CITY]
te2 = test[test["city"] == HOLD_OUT_CITY]
for name, feats in [("ML-A", FEAT_A), ("ML-B", FEAT_B)]:
    m2 = fit(tr2, feats)
    p = ghi_from_kt(m2.predict(te2[feats]), te2)
    print(f"\nTest 2 ({name}) on unseen city {HOLD_OUT_CITY}: nRMSE = "
          f"{rmse(te2['ghi'], p) / te2['ghi'].mean():.3f}  "
          f"(persistence there: {rmse(te2['ghi'], te2['p_pers']) / te2['ghi'].mean():.3f})")

# ----- Chart: nRMSE per city -----
tab.plot(kind="bar", figsize=(11, 5)); plt.ylabel("nRMSE"); plt.xticks(rotation=30)
plt.title("Irradiance forecast error by Maharashtra city (last 90 days)")
plt.tight_layout(); plt.savefig("outputs/maharashtra_forecast_by_city.png", dpi=120)
print("\nSaved outputs/maharashtra_forecast_by_city.png")