"""黑暗龜裂提醒模組（分頁 UI）。

機制邏輯在 rift.py；這個模組只負責介面與提醒排程。
狀態透過 get_state() / load_state() 與主程式交換，由 settings.py 統一儲存。
"""

from __future__ import annotations

import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, ttk
from typing import Callable

from rift import BOSSES, due_reminders, format_remaining, status as rift_status

APP_NAME = "黑沙小幫手"


class RiftTab(ttk.Frame):
    def __init__(self, parent, on_change: Callable[[], None], keep_topmost: Callable[[], bool]):
        super().__init__(parent)
        self.on_change = on_change
        self.keep_topmost = keep_topmost
        self.killed: dict[str, datetime | None] = {boss: None for boss in BOSSES}
        self._notified: set[str] = set()
        self._build()
        # 提醒開關與延遲分鐘一改就存檔，重開程式不會跳回預設
        for var in (self.remind_enabled_var, self.remind_delay_var):
            var.trace_add("write", lambda *_: self.on_change())
        self.refresh()
        self.after(30_000, self._reminder_tick)

    def _build(self) -> None:
        ttk.Label(
            self,
            text="六隻黑暗龜裂頭目被擊殺後 120 小時（5 天）重新出現；出現時為 5 級，每過 24 小時降 1 級（最低 1 級），不會消失。",
            wraplength=700, justify="left",
        ).pack(anchor="w", padx=12, pady=(8, 8))

        columns = ("boss", "killed", "spawn", "state")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=8)
        for col, label, width in (
            ("boss", "頭目", 150), ("killed", "上次擊殺", 170),
            ("spawn", "下次出現", 170), ("state", "狀態", 230),
        ):
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="center")
        self.tree.tag_configure("up", background="#4A2626", foreground="#FECACA")
        self.tree.tag_configure("soon", background="#453A1E", foreground="#FFE9A8")
        self.tree.tag_configure("wait", background="#23272F", foreground="#E8E6E1")
        self.tree.pack(fill="x", padx=12, pady=(0, 10))

        row = ttk.Frame(self)
        row.pack(fill="x", padx=12, pady=(0, 6))
        ttk.Button(row, text="⚔️ 選取的現在打完了", command=self._killed_now).pack(side="left")
        ttk.Button(row, text="⚔️ 全部打完了", command=self._killed_all).pack(side="left", padx=8)
        ttk.Button(row, text="清除選取紀錄", command=self._clear).pack(side="left")

        row2 = ttk.Frame(self)
        row2.pack(fill="x", padx=12, pady=(0, 6))
        ttk.Label(row2, text="手動設定擊殺時間").pack(side="left")
        self.time_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d %H:%M"))
        ttk.Entry(row2, textvariable=self.time_var, width=18).pack(side="left", padx=6)
        ttk.Button(row2, text="套用到選取的頭目", command=self._set_time).pack(side="left")

        row3 = ttk.Frame(self)
        row3.pack(fill="x", padx=12, pady=(6, 6))
        self.remind_enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(row3, text="開啟提醒（彈窗＋提示音）", variable=self.remind_enabled_var).pack(side="left")
        ttk.Label(row3, text="出現後").pack(side="left", padx=(14, 4))
        self.remind_delay_var = tk.StringVar(value="10")
        ttk.Combobox(
            row3, textvariable=self.remind_delay_var, width=6, state="readonly",
            values=["0", "5", "10", "15", "30", "60"],
        ).pack(side="left")
        ttk.Label(row3, text="分鐘彈窗提醒").pack(side="left", padx=4)

        ttk.Label(
            self,
            text="提醒只在這個程式開著的時候會跳出來；可以勾計算機分頁的「永遠置頂」，或把程式縮小放著。\n"
                 "小道消息：官方預告 2027-01-07 起黑暗龜裂改版，之後每週打一次艾達尼亞新龜裂就能拿六隻的獎勵，到時候這個模組會再跟著更新。",
            wraplength=700, justify="left", style="Compare.TLabel",
        ).pack(fill="x", padx=12, pady=(8, 12))

    # ------------------------------------------------------------ state
    def get_state(self) -> dict:
        return {
            "rifts": {
                boss: (when.isoformat() if when else None)
                for boss, when in self.killed.items()
            },
            "remind_enabled": self.remind_enabled_var.get(),
            "remind_delay": self.remind_delay_var.get(),
            "notified": sorted(self._notified),
        }

    def load_state(self, data: dict) -> None:
        for boss, value in (data.get("rifts") or {}).items():
            if boss in self.killed and value:
                try:
                    self.killed[boss] = datetime.fromisoformat(value)
                except ValueError:
                    pass
        self.remind_enabled_var.set(bool(data.get("remind_enabled", True)))
        self.remind_delay_var.set(str(data.get("remind_delay", "10")))
        # 已提醒過的出現週期存檔，重開程式不會再彈一次
        self._notified = {str(k) for k in (data.get("notified") or [])}
        self.refresh()

    # ------------------------------------------------------------ actions
    def _selected_boss_quiet(self) -> str | None:
        selection = self.tree.selection()
        return self.tree.item(selection[0], "values")[0] if selection else None

    def _selected_boss(self) -> str | None:
        selection = self.tree.selection()
        if not selection:
            messagebox.showinfo(APP_NAME, "先在清單裡點選一隻頭目。")
            return None
        return self.tree.item(selection[0], "values")[0]

    def _killed_now(self) -> None:
        boss = self._selected_boss()
        if boss:
            self.killed[boss] = datetime.now()
            self.on_change()
            self.refresh()

    def _killed_all(self) -> None:
        now = datetime.now()
        for boss in BOSSES:
            self.killed[boss] = now
        self.on_change()
        self.refresh()

    def _clear(self) -> None:
        boss = self._selected_boss()
        if boss:
            self.killed[boss] = None
            self.on_change()
            self.refresh()

    def _set_time(self) -> None:
        boss = self._selected_boss()
        if not boss:
            return
        try:
            when = datetime.strptime(self.time_var.get().strip(), "%Y-%m-%d %H:%M")
        except ValueError:
            messagebox.showwarning(APP_NAME, "時間格式請用：2026-12-21 21:00")
            return
        self.killed[boss] = when
        self.on_change()
        self.refresh()

    # ------------------------------------------------------------ display
    def refresh(self) -> None:
        now = datetime.now()
        soon = timedelta(minutes=30)
        selected = self._selected_boss_quiet()
        for row in self.tree.get_children():
            self.tree.delete(row)
        for boss in BOSSES:
            s = rift_status(boss, self.killed.get(boss), now)
            killed_text = s.last_killed.strftime("%m/%d %H:%M") if s.last_killed else "未記錄"
            spawn_text = s.next_spawn.strftime("%m/%d %H:%M") if s.next_spawn else "—"
            if s.last_killed is None:
                state, tag = "未記錄（可能已出現）", "up"
            elif s.spawned:
                state, tag = f"🔴 已出現！目前 {s.level} 級，快去打", "up"
            elif s.remaining <= soon:
                state, tag = f"🟡 快出現了，剩 {format_remaining(s.remaining)}", "soon"
            else:
                state, tag = f"⏳ 還要 {format_remaining(s.remaining)}", "wait"
            row_id = self.tree.insert("", "end", values=(boss, killed_text, spawn_text, state), tags=(tag,))
            if boss == selected:
                self.tree.selection_set(row_id)

    def _reminder_tick(self) -> None:
        self.refresh()
        if self.remind_enabled_var.get():
            now = datetime.now()
            delay = timedelta(minutes=int(self.remind_delay_var.get() or 0))
            # 出現後 delay 分鐘才彈窗（預設 10 分鐘）；同一週期只彈一次，
            # 已提醒紀錄會存檔，重開程式不會重複彈
            due_status, self._notified = due_reminders(
                self.killed, self._notified, now, delay
            )
            due = [
                f"{s.boss} 已出現 {format_remaining(now - s.next_spawn)}"
                f"（{s.level} 級），快去打！"
                for s in due_status
            ]
            if due:
                self.on_change()  # 先存下已提醒紀錄再彈窗
                root = self.winfo_toplevel()
                try:
                    import winsound
                    winsound.MessageBeep()
                except Exception:
                    root.bell()
                root.attributes("-topmost", True)
                messagebox.showinfo("🌀 黑暗龜裂提醒", "\n".join(due))
                if not self.keep_topmost():
                    root.attributes("-topmost", False)
        self.after(30_000, self._reminder_tick)
