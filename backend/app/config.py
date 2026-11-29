"""Carga de config/config.json (único archivo de configuración, sección 4)."""

import json
from functools import lru_cache
from pathlib import Path

from .models import AppConfig

ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT_DIR / "config" / "config.json"
DATA_DIR = ROOT_DIR / "data"
LOG_DIR = DATA_DIR / "logs"
CACHE_DIR = DATA_DIR / "cache"


@lru_cache
def get_config() -> AppConfig:
    with CONFIG_PATH.open(encoding="utf-8") as f:
        return AppConfig.model_validate(json.load(f))


def reload_config() -> AppConfig:
    get_config.cache_clear()
    return get_config()
