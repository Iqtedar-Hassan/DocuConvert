from __future__ import annotations

import importlib.util
import json
import os
import shutil
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "config" / "conversion_matrix.json"


def load_registry() -> dict:
    with REGISTRY_PATH.open("r", encoding="utf-8") as registry_file:
        return json.load(registry_file)


@lru_cache(maxsize=1)
def libreoffice_path() -> str | None:
    configured = os.environ.get("DOCUCONVERT_LIBREOFFICE_PATH", "").strip()
    if configured:
        return configured if Path(configured).is_file() else None
    return shutil.which("soffice") or shutil.which("libreoffice")


@lru_cache(maxsize=1)
def route_capabilities() -> list[dict]:
    result = []
    for route in load_registry()["routes"]:
        missing_modules = [
            module for module in route.get("requires", [])
            if importlib.util.find_spec(module) is None
        ]
        missing_binary = route.get("binary") == "libreoffice" and libreoffice_path() is None
        result.append({
            "source": route["source"],
            "target": route["target"],
            "available": not missing_modules and not missing_binary,
            "missing": missing_modules + (["libreoffice"] if missing_binary else []),
        })
    return result
