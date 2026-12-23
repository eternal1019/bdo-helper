"""料理鍊金大全模組：配方資料載入與搜尋邏輯。

資料在 recipes.json（2025 年後現行配方，台服譯名）。
介面在 ui_recipes.py。
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Recipe:
    name: str
    kind: str        # 料理 / 煉金 / 加工
    category: str
    level: str
    ingredients: tuple[tuple[str, int], ...]
    effect: str = ""
    note: str = ""

    def ingredient_text(self, times: int = 1) -> str:
        return "、".join(f"{name} ×{qty * times}" for name, qty in self.ingredients)


def _data_path() -> Path:
    # PyInstaller 打包後資料檔在暫存目錄 _MEIPASS
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base / "recipes.json"


def load_recipes() -> list[Recipe]:
    try:
        data = json.loads(_data_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    recipes = []
    for row in data.get("recipes", []):
        recipes.append(Recipe(
            name=row["name"],
            kind=row["kind"],
            category=row.get("category", ""),
            level=row.get("level", ""),
            ingredients=tuple((name, int(qty)) for name, qty in row.get("ingredients", [])),
            effect=row.get("effect", ""),
            note=row.get("note", ""),
        ))
    return recipes


def search(
    recipes: list[Recipe],
    query: str = "",
    kind: str = "全部",
    category: str = "全部",
) -> list[Recipe]:
    """關鍵字比對配方名、材料名與效果；kind/category 為篩選。"""
    q = query.strip()
    result = []
    for recipe in recipes:
        if kind != "全部" and recipe.kind != kind:
            continue
        if category != "全部" and recipe.category != category:
            continue
        if q:
            haystack = (recipe.name + recipe.effect + recipe.note + recipe.category
                        + "".join(n for n, _ in recipe.ingredients))
            if q not in haystack:
                continue
        result.append(recipe)
    return result


def categories(recipes: list[Recipe], kind: str = "全部") -> list[str]:
    seen: list[str] = []
    for recipe in recipes:
        if kind != "全部" and recipe.kind != kind:
            continue
        if recipe.category not in seen:
            seen.append(recipe.category)
    return seen
