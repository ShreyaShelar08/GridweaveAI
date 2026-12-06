import pandas as pd
import matplotlib
matplotlib.use("Agg")          # remove this line if you want a pop-up window
import matplotlib.pyplot as plt
from pv_model import simulate_plant, clear_sky_power

w = pd.read_csv("data/raw/forecast_nashik.csv", index_col=0)
w.index = pd.to_datetime(w.index, utc=True).tz_convert("Asia/Kolkata")

power = simulate_plant(w, capacity_kw=100, tilt=20, azimuth=180)
clear = clear_sky_power(w.index, capacity_kw=100, tilt=20, azimuth=180)

fig, ax = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
ax[0].plot(w.index, w["ghi"], color="orange"); ax[0].set_ylabel("GHI (W/m2)")
ax[0].set_title("Weather input: sunlight reaching the ground")
ax[1].plot(power.index, power, label="Expected output (with weather)")
ax[1].plot(clear.index, clear, "--", label="Clear-sky output (best case)")
ax[1].set_ylabel("Power (kW)"); ax[1].legend()
ax[1].set_title("100 kW plant, Nashik")
plt.tight_layout(); plt.savefig("outputs/day2_generation.png", dpi=120)
print("Saved outputs/day2_generation.png")
print("Total energy over the period (kWh):", round(power.sum(), 1))
print("Peak power (kW):", round(power.max(), 1))