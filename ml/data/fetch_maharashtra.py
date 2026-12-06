import time
import requests
import pandas as pd

TZ = "Asia/Kolkata"
CITIES = {                      # name: (latitude, longitude)
    "Nashik":       (19.9975, 73.7898),
    "Pune":         (18.5204, 73.8567),
    "Nagpur":       (21.1458, 79.0882),
    "Sambhajinagar": (19.8762, 75.3433),
    "Solapur":      (17.6599, 75.9064),
    "Kolhapur":     (16.7050, 74.2433),
    "Ratnagiri":    (16.9902, 73.3120),
}
HOURLY = ["shortwave_radiation", "direct_normal_irradiance", "diffuse_radiation",
          "temperature_2m", "cloud_cover", "wind_speed_10m"]
RENAME = {"shortwave_radiation": "ghi", "direct_normal_irradiance": "dni",
          "diffuse_radiation": "dhi", "temperature_2m": "temp_air",
          "wind_speed_10m": "wind_speed"}
CHUNKS = [("2023-01-01", "2023-12-31"), ("2024-01-01", "2024-12-31"),
          ("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-08-31")]

def get_history(lat, lon, start, end, tries=3):
    params = {"latitude": lat, "longitude": lon, "hourly": ",".join(HOURLY),
              "start_date": start, "end_date": end, "timezone": TZ,
              "wind_speed_unit": "ms"}
    for attempt in range(tries):
        r = requests.get("https://archive-api.open-meteo.com/v1/archive",
                         params=params, timeout=60)
        if r.status_code == 200:
            df = pd.DataFrame(r.json()["hourly"])
            df["time"] = pd.to_datetime(df["time"])
            return df.set_index("time").tz_localize(TZ).rename(columns=RENAME)
        print("  problem", r.status_code, "- waiting 30 s and retrying")
        time.sleep(30)
    r.raise_for_status()

if __name__ == "__main__":
    frames = []
    for city, (lat, lon) in CITIES.items():
        for start, end in CHUNKS:
            print(city, start, "to", end)
            part = get_history(lat, lon, start, end)
            part["city"], part["lat"], part["lon"] = city, lat, lon
            frames.append(part)
            time.sleep(2)                      # be polite to the free API
    allc = pd.concat(frames)
    allc.to_csv("data/raw/history_maharashtra.csv")
    print(allc.groupby("city").size())