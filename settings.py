"""設定儲存模組：各模組把自己的狀態交給這裡統一存成 JSON。

存放在 %APPDATA%\\BDODevourCalculator\\settings.json
（沿用舊版路徑，升級不會遺失價格與龜裂紀錄）。
"""

from __future__ import annotations

import json
import os
from pathlib import Path


def settings_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "BDODevourCalculator" / "settings.json"
    return Path.home() / ".bdo-devour-calculator" / "settings.json"


def load() -> dict:
    try:
        return json.loads(settings_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(data: dict) -> None:
    path = settings_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
