import time
import requests
import pandas as pd
from fetch_maharashtra import CITIES, TZ

URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
# "previous_day1" = the value that was forecast 24 hours before the hour it describes
HOURLY = ["shortwave_radiation_previous_day1", "cloud_cover_previous_day1",
          "temperature_2m_previous_day1", "relative_humidity_2m_previous_day1"]
RENAME = {"shortwave_radiation_previous_day1": "fc_ghi",
          "cloud_cover_previous_day1": "fc_cloud",
          "temperature_2m_previous_day1": "fc_temp",
          "relative_humidity_2m_previous_day1": "fc_rh"}
CHUNKS = [("2024-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31"),
          ("2026-01-01", "2026-08-31")]

def get_prev(lat, lon, start, end, tries=3):
    params = {"latitude": lat, "longitude": lon, "hourly": ",".join(HOURLY),
              "start_date": start, "end_date": end, "timezone": TZ}
    for attempt in range(tries):
        r = requests.get(URL, params=params, timeout=90)
        if r.status_code == 200:
            df = pd.DataFrame(r.json()["hourly"])
            df["time"] = pd.to_datetime(df["time"])
            return df.set_index("time").tz_localize(TZ).rename(columns=RENAME)
        print("  problem", r.status_code, r.text[:300])
        time.sleep(30)
    r.raise_for_status()

if __name__ == "__main__":
    frames = []
    for city, (lat, lon) in CITIES.items():
        for start, end in CHUNKS:
            print(city, start, "to", end)
            part = get_prev(lat, lon, start, end)
            part["city"] = city
            frames.append(part)
            time.sleep(2)
    allc = pd.concat(frames)
    allc.to_csv("data/raw/prevruns_maharashtra.csv")
    print(allc.groupby("city").size())
    print(allc.isna().mean().round(3))