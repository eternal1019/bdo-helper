"""料理鍊金大全模組（分頁 UI）：搜尋、篩選、配方詳情與批次材料計算。

資料與搜尋邏輯在 recipes.py + recipes.json。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from recipes import Recipe, categories, load_recipes, search


class RecipesTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.recipes: list[Recipe] = load_recipes()
        self._shown: list[Recipe] = []
        self._build()
        self.refresh()

    def _build(self) -> None:
        ttk.Label(
            self,
            text=f"共 {len(self.recipes)} 道配方（資料來自「黑沙配方大全」試算表）。搜尋框可打配方名、材料名或效果，例如「奶茶」或「蜂蜜」。",
            wraplength=700, justify="left",
        ).pack(anchor="w", padx=12, pady=(8, 8))

        row = ttk.Frame(self)
        row.pack(fill="x", padx=12, pady=(0, 8))
        ttk.Label(row, text="搜尋").pack(side="left")
        self.query_var = tk.StringVar()
        query_entry = ttk.Entry(row, textvariable=self.query_var, width=24)
        query_entry.pack(side="left", padx=(6, 14))
        query_entry.bind("<KeyRelease>", lambda _e: self.refresh())

        ttk.Label(row, text="種類").pack(side="left")
        self.kind_var = tk.StringVar(value="全部")
        kind_box = ttk.Combobox(
            row, textvariable=self.kind_var, width=8, state="readonly",
            values=["全部", "料理", "煉金", "加工"],
        )
        kind_box.pack(side="left", padx=(6, 14))
        kind_box.bind("<<ComboboxSelected>>", lambda _e: self._kind_changed())

        ttk.Label(row, text="分類").pack(side="left")
        self.category_var = tk.StringVar(value="全部")
        self.category_box = ttk.Combobox(
            row, textvariable=self.category_var, width=12, state="readonly",
            values=["全部"] + categories(self.recipes),
        )
        self.category_box.pack(side="left", padx=(6, 14))
        self.category_box.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        self.count_var = tk.StringVar()
        ttk.Label(row, textvariable=self.count_var).pack(side="left")

        columns = ("name", "kind", "category", "level", "ingredients")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col, label, width in (
            ("name", "配方", 190), ("kind", "種類", 60), ("category", "分類", 90),
            ("level", "需求等級", 80), ("ingredients", "材料", 320),
        ):
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="w" if col in ("name", "ingredients") else "center")
        self.tree.tag_configure("cooking", background="#23272F", foreground="#E8E6E1")
        self.tree.tag_configure("alchemy", background="#2A2733", foreground="#EDE9FE")
        self.tree.tag_configure("processing", background="#22302A", foreground="#DCFCE7")
        self.tree.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        self.tree.bind("<<TreeviewSelect>>", lambda _e: self._show_detail())

        detail_row = ttk.Frame(self)
        detail_row.pack(fill="x", padx=12, pady=(0, 6))
        ttk.Label(detail_row, text="製作次數").pack(side="left")
        self.times_var = tk.StringVar(value="1")
        times_entry = ttk.Entry(detail_row, textvariable=self.times_var, width=8)
        times_entry.pack(side="left", padx=6)
        times_entry.bind("<KeyRelease>", lambda _e: self._show_detail())
        ttk.Label(detail_row, text="（下方材料數量會自動乘上次數，方便備料）").pack(side="left")

        self.detail_var = tk.StringVar(value="點選上方任一配方，這裡會顯示完整材料與效果。")
        ttk.Label(
            self, textvariable=self.detail_var, wraplength=700,
            justify="left", style="Summary.TLabel",
        ).pack(fill="x", padx=12, pady=(0, 12))

    def _kind_changed(self) -> None:
        self.category_var.set("全部")
        self.category_box.configure(
            values=["全部"] + categories(self.recipes, self.kind_var.get())
        )
        self.refresh()

    def refresh(self) -> None:
        self._shown = search(
            self.recipes, self.query_var.get(), self.kind_var.get(), self.category_var.get()
        )
        for row in self.tree.get_children():
            self.tree.delete(row)
        for recipe in self._shown:
            self.tree.insert("", "end", values=(
                recipe.name, recipe.kind, recipe.category,
                recipe.level or "—", recipe.ingredient_text(),
            ), tags=({"料理": "cooking", "煉金": "alchemy"}.get(recipe.kind, "processing"),))
        self.count_var.set(f"顯示 {len(self._shown)} 道")
        if self._shown:
            first = self.tree.get_children()[0]
            self.tree.selection_set(first)
            self._show_detail()
        else:
            self.detail_var.set("找不到符合的配方，換個關鍵字試試。")

    def _selected(self) -> Recipe | None:
        selection = self.tree.selection()
        if not selection:
            return None
        index = self.tree.index(selection[0])
        return self._shown[index] if index < len(self._shown) else None

    def _show_detail(self) -> None:
        recipe = self._selected()
        if recipe is None:
            return
        try:
            times = max(1, int(self.times_var.get() or 1))
        except ValueError:
            times = 1
        lines = [
            f"【{recipe.kind}·{recipe.category}】{recipe.name}"
            + (f"（需求等級：{recipe.level}）" if recipe.level else ""),
            f"材料（製作 {times} 次）：{recipe.ingredient_text(times)}",
        ]
        if recipe.effect:
            lines.append(f"效果：{recipe.effect}")
        if recipe.note:
            lines.append(f"備註：{recipe.note}")
        self.detail_var.set("\n".join(lines))
