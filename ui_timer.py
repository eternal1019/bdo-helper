"""料理計時器模組（分頁 UI）：輸入秒數，時間到彈窗＋提示音提醒。

兩種用法：
- 直接輸入總秒數倒數
- 輸入單次料理秒數 × 製作次數，自動算總時間（掛機料理備料用）
"""

from __future__ import annotations

import time
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk
from typing import Callable

from timer_core import finish_clock_text, format_duration, total_seconds

APP_NAME = "黑沙小幫手"


class TimerTab(ttk.Frame):
    def __init__(self, parent, on_change: Callable[[], None]):
        super().__init__(parent)
        self.on_change = on_change
        self._deadline: float | None = None   # time.monotonic() 截止點
        self._remaining_when_paused: float | None = None
        self._total: float = 0.0
        self._tick_id: str | None = None
        self._build()

    def _build(self) -> None:
        ttk.Label(
            self,
            text="輸入秒數開始倒數，時間到會彈窗＋提示音提醒。可以直接填總秒數，"
                 "或用「單次秒數 × 次數」算掛機料理的總時間。",
            wraplength=700, justify="left",
        ).pack(anchor="w", padx=12, pady=(8, 10))

        box = ttk.LabelFrame(self, text="設定時間")
        box.pack(fill="x", padx=12, pady=(0, 10))

        row1 = ttk.Frame(box)
        row1.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Label(row1, text="總秒數").pack(side="left")
        self.seconds_var = tk.StringVar(value="60")
        entry = ttk.Entry(row1, textvariable=self.seconds_var, width=10)
        entry.pack(side="left", padx=(6, 8))
        entry.bind("<KeyRelease>", lambda _e: self._sync_from_total())
        for label, secs in (("1 分鐘", 60), ("5 分鐘", 300), ("10 分鐘", 600), ("30 分鐘", 1800), ("1 小時", 3600)):
            ttk.Button(
                row1, text=label,
                command=lambda s=secs: self._set_total(s),
            ).pack(side="left", padx=3)

        row2 = ttk.Frame(box)
        row2.pack(fill="x", padx=8, pady=(4, 8))
        ttk.Label(row2, text="單次料理").pack(side="left")
        self.per_craft_var = tk.StringVar(value="1.1")
        per_entry = ttk.Entry(row2, textvariable=self.per_craft_var, width=8)
        per_entry.pack(side="left", padx=6)
        per_entry.bind("<KeyRelease>", lambda _e: self._sync_from_craft())
        ttk.Label(row2, text="秒 ×").pack(side="left")
        self.count_var = tk.StringVar(value="100")
        count_entry = ttk.Entry(row2, textvariable=self.count_var, width=10)
        count_entry.pack(side="left", padx=6)
        count_entry.bind("<KeyRelease>", lambda _e: self._sync_from_craft())
        ttk.Label(row2, text="次").pack(side="left")
        self.calc_var = tk.StringVar()
        ttk.Label(row2, textvariable=self.calc_var).pack(side="left", padx=(14, 0))

        self.display_var = tk.StringVar(value="1:00")
        ttk.Label(
            self, textvariable=self.display_var,
            font=("Microsoft JhengHei UI", 56, "bold"), foreground="#F59E0B",
        ).pack(pady=(6, 2))
        self.finish_var = tk.StringVar()
        ttk.Label(self, textvariable=self.finish_var).pack(pady=(0, 8))

        self.progress = ttk.Progressbar(self, maximum=100, value=0)
        self.progress.pack(fill="x", padx=12, pady=(0, 12))

        row3 = ttk.Frame(self)
        row3.pack(pady=(0, 8))
        self.start_button = ttk.Button(
            row3, text="▶️ 開始計時", command=self.start, style="Accent.TButton"
        )
        self.start_button.pack(side="left", padx=6)
        self.pause_button = ttk.Button(row3, text="⏸️ 暫停", command=self.pause, state="disabled")
        self.pause_button.pack(side="left", padx=6)
        ttk.Button(row3, text="🔄 重置", command=self.reset).pack(side="left", padx=6)

        row4 = ttk.Frame(self)
        row4.pack()
        self.repeat_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            row4, text="時間到後自動重新計時（循環提醒）",
            variable=self.repeat_var, command=self.on_change,
        ).pack(side="left")

        self._sync_from_total()

    # ------------------------------------------------------------ state
    def get_state(self) -> dict:
        return {
            "timer_seconds": self.seconds_var.get(),
            "timer_per_craft": self.per_craft_var.get(),
            "timer_count": self.count_var.get(),
            "timer_repeat": self.repeat_var.get(),
        }

    def load_state(self, data: dict) -> None:
        if data.get("timer_seconds"):
            self.seconds_var.set(str(data["timer_seconds"]))
        if data.get("timer_per_craft"):
            self.per_craft_var.set(str(data["timer_per_craft"]))
        if data.get("timer_count"):
            self.count_var.set(str(data["timer_count"]))
        self.repeat_var.set(bool(data.get("timer_repeat", False)))
        self._sync_from_total()

    # ------------------------------------------------------------ input sync
    def _set_total(self, seconds: float) -> None:
        self.seconds_var.set(str(int(seconds)))
        self._sync_from_total()
        self.on_change()

    def _sync_from_total(self) -> None:
        try:
            seconds = float(self.seconds_var.get() or 0)
        except ValueError:
            seconds = 0
        if self._deadline is None and self._remaining_when_paused is None:
            self.display_var.set(format_duration(seconds))
            self.progress.configure(value=0)
        self._update_calc_label()
        self.on_change()

    def _sync_from_craft(self) -> None:
        try:
            total = total_seconds(
                float(self.per_craft_var.get() or 0), int(self.count_var.get() or 0)
            )
        except ValueError:
            return
        self.seconds_var.set(f"{total:g}")
        self._sync_from_total()

    def _update_calc_label(self) -> None:
        try:
            per = float(self.per_craft_var.get() or 0)
            count = int(self.count_var.get() or 0)
            total = total_seconds(per, count)
        except ValueError:
            self.calc_var.set("")
            return
        now = datetime.now()
        self.calc_var.set(
            f"= {total:g} 秒（{format_duration(total)}），"
            f"現在開始約 {finish_clock_text(now.hour, now.minute, total)} 完成"
        )

    # ------------------------------------------------------------ control
    def start(self) -> None:
        if self._remaining_when_paused is not None:
            remaining = self._remaining_when_paused
            self._remaining_when_paused = None
        else:
            try:
                remaining = float(self.seconds_var.get() or 0)
            except ValueError:
                messagebox.showwarning(APP_NAME, "請輸入正確的秒數，例如 90 或 1.5。")
                return
            if remaining <= 0:
                messagebox.showwarning(APP_NAME, "秒數要大於 0 喔。")
                return
            self._total = remaining
        self._deadline = time.monotonic() + remaining
        finish = datetime.now() + timedelta(seconds=remaining)
        self.finish_var.set(f"預計 {finish:%H:%M:%S} 完成")
        self.start_button.configure(state="disabled")
        self.pause_button.configure(state="normal", text="⏸️ 暫停")
        self._tick()

    def pause(self) -> None:
        if self._deadline is not None:
            self._remaining_when_paused = max(0.0, self._deadline - time.monotonic())
            self._deadline = None
            self._cancel_tick()
            self.start_button.configure(state="normal", text="▶️ 繼續")
            self.pause_button.configure(state="disabled")
            self.finish_var.set("已暫停")

    def reset(self) -> None:
        self._deadline = None
        self._remaining_when_paused = None
        self._cancel_tick()
        self.start_button.configure(state="normal", text="▶️ 開始計時")
        self.pause_button.configure(state="disabled", text="⏸️ 暫停")
        self.finish_var.set("")
        self._sync_from_total()

    def _cancel_tick(self) -> None:
        if self._tick_id is not None:
            self.after_cancel(self._tick_id)
            self._tick_id = None

    def _tick(self) -> None:
        if self._deadline is None:
            return
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            self._finish()
            return
        self.display_var.set(format_duration(remaining))
        if self._total > 0:
            self.progress.configure(value=100 * (1 - remaining / self._total))
        self._tick_id = self.after(200, self._tick)

    def _finish(self) -> None:
        self._deadline = None
        self.display_var.set("0:00")
        self.progress.configure(value=100)
        self.finish_var.set("時間到！")
        self.start_button.configure(state="normal", text="▶️ 開始計時")
        self.pause_button.configure(state="disabled")
        root = self.winfo_toplevel()
        try:
            import winsound
            for _ in range(3):
                winsound.Beep(880, 250)
        except Exception:
            root.bell()
        root.deiconify()
        root.attributes("-topmost", True)
        messagebox.showinfo("⏲️ 料理計時器", "時間到！料理應該完成了，快去看看。")
        root.attributes("-topmost", False)
        if self.repeat_var.get():
            self.start()
