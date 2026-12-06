"""Central settings. Everything can be overridden with environment variables (or a .env loaded by your shell)."""
import os
from dataclasses import dataclass


def _load_dotenv(path: str = ".env") -> None:
    """Read KEY=VALUE lines from a .env file in the current folder. Real environment variables win."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    api_base: str
    api_email: str
    api_password: str
    data_dir: str
    timezone: str
    system_loss: float        # soiling + wiring + mismatch (PVWatts default is 0.14)
    dc_ac_ratio: float        # DC nameplate / inverter AC rating
    grid_tariff_inr_kwh: float  # reference grid tariff used by price recommendation (SET FROM THE MSEDCL RESEARCH)
    default_tax_percent: float  # MUST equal the backend's tax rate (its invoice is the source of truth); reconciliation reports any difference


def get_settings() -> Settings:
    _load_dotenv()
    e = os.environ.get
    return Settings(
        api_base=e("GW_API_BASE", "http://127.0.0.1:8000"),
        api_email=e("GW_API_EMAIL", ""),
        api_password=e("GW_API_PASSWORD", ""),
        data_dir=e("GW_ML_DATA_DIR", "./ml_data"),
        timezone=e("GW_TIMEZONE", "Asia/Kolkata"),
        system_loss=float(e("GW_SYSTEM_LOSS", "0.14")),
        dc_ac_ratio=float(e("GW_DC_AC_RATIO", "1.15")),
        grid_tariff_inr_kwh=float(e("GW_GRID_TARIFF", "8.0")),
        default_tax_percent=float(e("GW_TAX_PERCENT", "0")),
    )
