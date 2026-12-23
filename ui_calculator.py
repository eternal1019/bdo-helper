"""吞噬疊層計算機模組（分頁 UI）。

演算法在 core.py；這個模組只負責介面。
狀態透過 get_state() / load_state() 與主程式交換，由 settings.py 統一儲存。
"""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from core import ITEMS, single_item_solutions, solve
from prices import fetch_tw_prices

APP_NAME = "黑沙小幫手"


class CalculatorTab(ttk.Frame):
    def __init__(self, parent, on_change: Callable[[], None]):
        super().__init__(parent)
        self.on_change = on_change
        self._build()
        # 欄位一改就存檔，不用等按計算；關掉程式也不會遺失價格與持有數量
        for var in [self.current_var, self.target_var, self.owned_free_var,
                    *self.price_vars.values(), *self.owned_vars.values()]:
            var.trace_add("write", lambda *_: self.on_change())

    def _build(self) -> None:
        ttk.Label(
            self,
            text="輸入目前與目標疊層，算出五種吞噬道具混吃的最便宜組合。價格單位：億銀幣。",
        ).pack(anchor="w", padx=12, pady=(8, 8))

        top = ttk.Frame(self)
        top.pack(fill="x", padx=12)
        ttk.Label(top, text="目前疊層").pack(side="left")
        self.current_var = tk.StringVar(value="200")
        ttk.Entry(top, textvariable=self.current_var, width=8).pack(side="left", padx=(6, 16))
        ttk.Label(top, text="目標疊層").pack(side="left")
        self.target_var = tk.StringVar(value="300")
        ttk.Entry(top, textvariable=self.target_var, width=8).pack(side="left", padx=(6, 16))
        self.owned_free_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="持有道具以 0 成本計算", variable=self.owned_free_var).pack(side="left")
        self.topmost_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            top, text="永遠置頂", variable=self.topmost_var,
            command=lambda: self.winfo_toplevel().attributes("-topmost", self.topmost_var.get()),
        ).pack(side="left", padx=(12, 0))

        table = ttk.LabelFrame(self, text="道具價格與持有數量（可修改，自動儲存）")
        table.pack(fill="x", padx=12, pady=10)
        for col, label in enumerate(("道具", "價格（億）", "持有數量", "備註")):
            ttk.Label(table, text=label).grid(row=0, column=col, sticky="w", padx=6, pady=4)
        self.price_vars: dict[str, tk.StringVar] = {}
        self.owned_vars: dict[str, tk.StringVar] = {}
        for row, item in enumerate(ITEMS, start=1):
            ttk.Label(table, text=item.name).grid(row=row, column=0, sticky="w", padx=6, pady=3)
            price_var = tk.StringVar(value=str(item.default_price))
            self.price_vars[item.key] = price_var
            price_entry = ttk.Entry(table, textvariable=price_var, width=12)
            price_entry.grid(row=row, column=1, padx=6, pady=3)
            if not item.marketable:
                price_entry.state(["disabled"])
            owned_var = tk.StringVar(value="0")
            self.owned_vars[item.key] = owned_var
            ttk.Entry(table, textvariable=owned_var, width=10).grid(row=row, column=2, padx=6, pady=3)
            ttk.Label(table, text=item.note).grid(row=row, column=3, sticky="w", padx=6, pady=3)
        table.columnconfigure(3, weight=1)
        self.price_status_var = tk.StringVar(
            value="啟動時會自動抓 bdolytics 台服現價；抓不到就沿用上次價格。微弱為活動道具，只能吃持有數量。")
        ttk.Label(table, textvariable=self.price_status_var).grid(
            row=len(ITEMS) + 1, column=0, columnspan=3, sticky="w", padx=6, pady=(4, 6))
        ttk.Button(table, text="🔄 立即更新現價", command=self.refresh_prices).grid(
            row=len(ITEMS) + 1, column=3, sticky="e", padx=6, pady=(4, 6))

        ttk.Button(self, text="🧮 計算最優解", command=self.calculate, style="Accent.TButton").pack(pady=(0, 8))

        self.summary_var = tk.StringVar()
        ttk.Label(self, textvariable=self.summary_var, wraplength=920, justify="left", style="Summary.TLabel").pack(
            fill="x", padx=12, pady=(0, 6)
        )

        columns = ("step", "item", "route", "gain", "cost")
        self.tree = ttk.Treeview(self, columns=columns, show="headings")
        for col, label, width in (
            ("step", "#", 40), ("item", "吃什麼", 300), ("route", "層數變化", 130),
            ("gain", "增加", 70), ("cost", "成本（億）", 110),
        ):
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="w" if col == "item" else "center")
        self.tree.tag_configure("even", background="#23272F", foreground="#E8E6E1")
        self.tree.tag_configure("odd", background="#2A2D33", foreground="#E8E6E1")
        self.tree.pack(fill="both", expand=True, padx=12, pady=(0, 8))

        self.compare_var = tk.StringVar()
        ttk.Label(self, textvariable=self.compare_var, wraplength=920, justify="left", style="Compare.TLabel").pack(
            fill="x", padx=12, pady=(0, 12)
        )

    # ------------------------------------------------------------ 現價
    def refresh_prices(self) -> None:
        self.price_status_var.set("正在抓 bdolytics 台服現價…")

        def work() -> None:
            prices = fetch_tw_prices()
            self.after(0, lambda: self._apply_prices(prices))

        threading.Thread(target=work, daemon=True).start()

    def _apply_prices(self, prices: dict) -> None:
        if not prices:
            self.price_status_var.set(
                "這次沒抓到台服現價（網路或網站暫時沒回應），沿用目前價格，可按「立即更新現價」再試。")
            return
        for key, value in prices.items():
            if key in self.price_vars:
                self.price_vars[key].set(str(value))
        from datetime import datetime
        now = datetime.now().strftime("%m/%d %H:%M")
        self.price_status_var.set(f"已更新台服現價（bdolytics，{now} 抓取，共 {len(prices)} 種）。")
        self.on_change()

    # ------------------------------------------------------------ state
    def get_state(self) -> dict:
        try:
            return {
                "current": int(self.current_var.get()),
                "target": int(self.target_var.get()),
                "owned_free": self.owned_free_var.get(),
                "prices": {k: float(v.get() or 0) for k, v in self.price_vars.items()},
                "owned": {k: int(v.get() or 0) for k, v in self.owned_vars.items()},
            }
        except ValueError:
            return {}

    def load_state(self, data: dict) -> None:
        self.current_var.set(str(data.get("current", "200")))
        self.target_var.set(str(data.get("target", "300")))
        self.owned_free_var.set(bool(data.get("owned_free", True)))
        # 2026-12-21 修正：舊版 Windows 預設價（一般 14.4／精製 29.9 億）
        # 與網頁版同日參考價不一致，會算出不同最優解。若存檔仍是舊預設值，
        # 自動換成修正後的預設價；使用者自己改過的價格不受影響。
        old_defaults = {"origin": 14.4, "refined": 29.9}
        # 2026-12-23：一般吞噬台服價 10.9 → 10.8 億（bdolytics 台灣區）
        for key, value in (data.get("prices") or {}).items():
            if key in self.price_vars:
                if (key in old_defaults and float(value) == old_defaults[key]) or (
                    key == "origin" and float(value) == 10.9
                ):
                    value = next(i.default_price for i in ITEMS if i.key == key)
                self.price_vars[key].set(str(value))
        for key, value in (data.get("owned") or {}).items():
            if key in self.owned_vars:
                self.owned_vars[key].set(str(value))

    # ------------------------------------------------------------ logic
    def calculate(self) -> None:
        try:
            current = int(self.current_var.get())
            target = int(self.target_var.get())
            prices = {k: float(v.get() or 0) for k, v in self.price_vars.items()}
            owned = {k: int(v.get() or 0) for k, v in self.owned_vars.items()}
            if any(p < 0 for p in prices.values()) or any(o < 0 for o in owned.values()):
                raise ValueError("價格與持有數量不能是負數。")
            solution = solve(current, target, prices, owned, self.owned_free_var.get())
            singles = single_item_solutions(current, target, prices, owned, self.owned_free_var.get())
        except ValueError as exc:
            messagebox.showwarning(APP_NAME, str(exc) or "請確認輸入的數字。")
            return
        self.on_change()

        for row in self.tree.get_children():
            self.tree.delete(row)
        if solution is None:
            self.summary_var.set("用目前的道具與持有數量無法到達目標層數。")
            self.compare_var.set("")
            return

        names = {item.key: item.name for item in ITEMS}
        combo = "＋".join(f"{names[k]} ×{c}" for k, c in solution.counts.items())
        self.summary_var.set(
            f"最優解：{combo}\n"
            f"{current} → {solution.final_stack} 層｜實際支出 {solution.cash_total:,.1f} 億銀幣"
            f"｜以市價計 {solution.market_total:,.1f} 億"
        )
        for n, step in enumerate(solution.steps, start=1):
            self.tree.insert("", "end", values=(
                n, step.item_name, f"{step.from_stack} → {step.to_stack}",
                f"+{step.gain}", f"{step.cash_cost:,.1f}",
            ), tags=("odd" if n % 2 else "even",))

        lines = []
        for item in ITEMS:
            single = singles[item.key]
            if single is None:
                lines.append(f"只吃{item.name}：無法到達")
            else:
                diff = single.cash_total - solution.cash_total
                lines.append(
                    f"只吃{item.name}：×{sum(single.counts.values())}，"
                    f"{single.cash_total:,.1f} 億（比最優解貴 {diff:,.1f} 億）"
                )
        self.compare_var.set("單一種道具比較：\n" + "\n".join(lines))
