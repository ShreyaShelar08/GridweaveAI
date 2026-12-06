import requests
import pandas as pd

LAT, LON = 19.9975, 73.7898          # Nashik
TZ = "Asia/Kolkata"
HOURLY = ["shortwave_radiation", "direct_normal_irradiance", "diffuse_radiation",
          "temperature_2m", "cloud_cover", "wind_speed_10m"]
RENAME = {"shortwave_radiation": "ghi", "direct_normal_irradiance": "dni",
          "diffuse_radiation": "dhi", "temperature_2m": "temp_air",
          "wind_speed_10m": "wind_speed"}

def _to_df(data):
    df = pd.DataFrame(data["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    df = df.set_index("time").tz_localize(TZ)
    return df.rename(columns=RENAME)

def get_forecast(past_days=1, forecast_days=2):
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": LAT, "longitude": LON, "hourly": ",".join(HOURLY),
        "timezone": TZ, "past_days": past_days, "forecast_days": forecast_days,
        "wind_speed_unit": "ms"}, timeout=30)
    r.raise_for_status()
    return _to_df(r.json())

def get_history(start_date, end_date):
    r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
        "latitude": LAT, "longitude": LON, "hourly": ",".join(HOURLY),
        "start_date": start_date, "end_date": end_date,
        "timezone": TZ, "wind_speed_unit": "ms"}, timeout=60)
    r.raise_for_status()
    return _to_df(r.json())

if __name__ == "__main__":
    f = get_forecast()
    f.to_csv("data/raw/forecast_nashik.csv")
    print(f.head(24))
    h = get_history("2025-01-01", "2025-12-31")
    h.to_csv("data/raw/history_nashik_2025.csv")
    print("History rows:", len(h))