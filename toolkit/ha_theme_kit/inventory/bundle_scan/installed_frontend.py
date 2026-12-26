import importlib.metadata
import importlib.util
from pathlib import Path


def installed_frontend_directory() -> Path:
    spec = importlib.util.find_spec("hass_frontend")
    if spec is None or spec.origin is None:
        raise RuntimeError("hass_frontend is not installed; run `uv sync` first")
    return Path(spec.origin).parent / "frontend_latest"


def installed_frontend_version() -> str:
    return importlib.metadata.version("home-assistant-frontend")
