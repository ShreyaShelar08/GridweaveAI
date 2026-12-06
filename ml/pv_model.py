import pandas as pd
import pvlib
from pvlib.location import Location
from pvlib.temperature import TEMPERATURE_MODEL_PARAMETERS

LAT, LON, TZ = 19.9975, 73.7898, "Asia/Kolkata"

def simulate_plant(weather, capacity_kw=100, tilt=20, azimuth=180,
                   lat=LAT, lon=LON, tz=TZ, system_loss=0.86):
    """weather: hourly DataFrame with columns ghi, dni, dhi, temp_air, wind_speed.
    Returns the plant's AC power in kW for every hour."""
    loc = Location(lat, lon, tz=tz)
    solpos = loc.get_solarposition(weather.index)

    poa = pvlib.irradiance.get_total_irradiance(
        surface_tilt=tilt, surface_azimuth=azimuth,
        solar_zenith=solpos["apparent_zenith"], solar_azimuth=solpos["azimuth"],
        dni=weather["dni"], ghi=weather["ghi"], dhi=weather["dhi"])

    params = TEMPERATURE_MODEL_PARAMETERS["sapm"]["open_rack_glass_glass"]
    t_cell = pvlib.temperature.sapm_cell(poa["poa_global"], weather["temp_air"],
                                         weather["wind_speed"], **params)

    pdc = pvlib.pvsystem.pvwatts_dc(poa["poa_global"], t_cell,
                                    pdc0=capacity_kw, gamma_pdc=-0.004)
    return (pdc * system_loss).clip(lower=0).rename("power_kw")

def clear_sky_power(index, **kw):
    loc = Location(LAT, LON, tz=TZ)
    cs = loc.get_clearsky(index)
    w = pd.DataFrame({"ghi": cs["ghi"], "dni": cs["dni"], "dhi": cs["dhi"],
                      "temp_air": 30.0, "wind_speed": 1.0}, index=index)
    return simulate_plant(w, **kw).rename("clearsky_kw")