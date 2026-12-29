"""Settings from backend/.env, and where data is kept."""
import os
from pathlib import Path

from dotenv import dotenv_values

BACKEND = Path(__file__).resolve().parent.parent
DEMO = BACKEND / "data" / "demo"


def setting(name: str, default: str = "") -> str:
    """Read a setting. The .env file is read each time, so a new key works without a restart.

    Online there is no .env file, so the setting comes from the hosting service instead.
    """
    value = (dotenv_values(BACKEND / ".env").get(name) or os.getenv(name) or default).strip()
    return default if value == "your_api_key_here" else value


FRONTEND_ORIGIN = setting("FRONTEND_ORIGIN", "http://localhost:5173")
