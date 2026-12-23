"""黑沙小幫手 — Windows 版（模組化架構）

Run:      python main.py
Build:    build_exe.bat   (produces dist\\BDOHelper.exe)

模組一覽（每個功能一塊，之後要加新功能就多一個模組）：
    core.py           吞噬道具增量表 + 最優解演算法
    rift.py           黑暗龜裂機制（120 小時重生、等級衰減）
    ui_calculator.py  吞噬疊層計算機分頁
    ui_rift.py        黑暗龜裂提醒分頁
    recipes.py        料理鍊金配方資料與搜尋（recipes.json）
    ui_recipes.py     料理鍊金大全分頁
    theme.py          共用亮色暖金主題
    settings.py       設定統一儲存
    tray.py           系統匣圖示與開機自動啟動
    timer_core.py     料理計時計算
    ui_timer.py       料理計時器分頁

只使用 Python 標準函式庫。
"""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import settings
import tray
import updater
from theme import apply_theme
from ui_calculator import CalculatorTab
from ui_recipes import RecipesTab
from ui_rift import RiftTab
from ui_timer import TimerTab

APP_NAME = "黑沙小幫手"


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title(f"{APP_NAME} · 黑哥們")
        root.geometry("760x840")
        root.minsize(660, 680)
        apply_theme(root, dark=True)
        try:
            base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
            from icon_data import ensure_icon

            root.iconbitmap(default=str(ensure_icon(base)))
        except Exception:
            pass

        header = ttk.Frame(root)
        header.pack(fill="x", padx=12, pady=(10, 6))
        ttk.Label(header, text="🌑 黑沙小幫手", style="Header.TLabel").pack(side="left")
        ttk.Label(header, text=f"v{updater.VERSION}", foreground="#A16207").pack(side="left", padx=(6, 0))
        self.dark_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            header, text="黑色版", variable=self.dark_var,
            command=self._toggle_theme,
        ).pack(side="right", padx=(12, 0))
        ttk.Button(header, text="⏻ 結束程式", command=self._exit).pack(
            side="right", padx=(12, 0)
        )
        self.autostart_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            header, text="開機自動啟動", variable=self.autostart_var,
            command=self._toggle_autostart,
        ).pack(side="right", padx=(12, 0))
        self.tray_on_close_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            header, text="縮小至右下角", variable=self.tray_on_close_var,
            command=self.persist,
        ).pack(side="right")
        notebook = ttk.Notebook(root)
        notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.notebook = notebook
        self._ready = False  # 載入存檔期間不觸發存檔，避免預設值蓋掉舊紀錄

        # 每個模組一個分頁；狀態變更時通知主程式統一存檔
        self.calculator = CalculatorTab(notebook, on_change=self.persist)
        self.rift = RiftTab(
            notebook,
            on_change=self.persist,
            keep_topmost=lambda: self.calculator.topmost_var.get(),
        )
        notebook.add(self.calculator, text="🧮 吞噬疊層計算機")
        notebook.add(self.rift, text="🌀 黑暗龜裂提醒")
        self.recipes = RecipesTab(notebook)
        notebook.add(self.recipes, text="🍳 料理煉金加工")
        self.timer = TimerTab(notebook, on_change=self.persist)
        notebook.add(self.timer, text="⏲️ 料理計時器")

        data = settings.load()
        self.calculator.load_state(data)
        self.rift.load_state(data)
        self.timer.load_state(data)
        self.tray_on_close_var.set(bool(data.get("tray_on_close", True)))
        self.dark_var.set(bool(data.get("dark_mode", True)))
        self._apply_dark()
        # 第一次跑：預設開啟開機自動啟動；之後以使用者的勾選為準。
        # 每次啟動都把登錄裡的路徑刷新成目前這份程式的位置：
        # 使用者下載新版解壓到別的資料夾時，開機才不會啟動到舊版，
        # 或舊資料夾刪掉後自動啟動直接失效。
        desired_autostart = bool(data.get("autostart", True))
        tray.set_autostart(desired_autostart)
        self.autostart_var.set(tray.autostart_enabled())
        self.tray_icon = tray.TrayIcon(
            root, on_open=self._restore, on_exit=self._exit,
            on_hide=self._minimize_to_tray,
        )
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._ready = True
        self.persist()
        self.calculator.calculate()
        root.bind("<Return>", lambda _e: self.calculator.calculate())

    def check_update(self) -> None:
        import threading

        def work() -> None:
            info = updater.check_for_update()
            if info:
                self.root.after(0, lambda: self._prompt_update(info))

        threading.Thread(target=work, daemon=True).start()

    def _prompt_update(self, info: dict) -> None:
        from tkinter import messagebox

        notes = info.get("notes", "")
        if not messagebox.askyesno(
            "黑沙小幫手有新版",
            f"發現新版 v{info['version']}（目前 v{updater.VERSION}）。\n{notes}\n\n要現在自動更新並重新啟動嗎？",
        ):
            return
        try:
            updater.download_and_apply(info, str(Path(__file__).parent))
        except Exception as exc:
            messagebox.showerror("更新失敗", f"下載或覆蓋失敗：{exc}\n舊版照常可用。")
            return
        self.persist()
        updater.restart_app(str(Path(__file__).parent))

    def _apply_dark(self) -> None:
        dark = self.dark_var.get()
        apply_theme(self.root, dark=dark)
        for tab in (self.calculator, self.rift, self.recipes):
            tab.set_dark(dark)

    def _toggle_theme(self) -> None:
        self._apply_dark()
        self.persist()

    # -------------------------------------------------- 系統匣 / 自動啟動
    def _toggle_autostart(self) -> None:
        tray.set_autostart(self.autostart_var.get())
        self.autostart_var.set(tray.autostart_enabled())
        self.persist()

    def _on_close(self) -> None:
        if self.tray_on_close_var.get():
            self._minimize_to_tray()
        else:
            self._exit()

    def _minimize_to_tray(self) -> None:
        if self.tray_icon.show():
            self.root.withdraw()  # 縮小至右下角系統匣，提醒照常運作
            self.tray_icon.notify(
                "黑沙小幫手",
                "已縮小至右下角。左鍵點圖示顯示視窗，右鍵可選顯示／隱藏／結束程式。",
            )
        else:
            from tkinter import messagebox
            messagebox.showwarning(
                "黑沙小幫手",
                "縮小至右下角失敗，先縮到工作列。\n"
                f"錯誤：{self.tray_icon.last_error or '未知'}\n"
                "把這個畫面截圖給黑哥們。",
            )
            self.root.iconify()

    def _restore(self) -> None:
        # 圖示保留在系統匣，之後還能右鍵選顯示／隱藏／結束
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _exit(self) -> None:
        self.tray_icon.hide()
        self.root.destroy()

    def persist(self) -> None:
        if not self._ready:
            return
        # 以現有存檔為底再覆蓋：某分頁輸入到一半（例如價格欄清空）
        # get_state 回傳空值時，不會把其他設定一起洗掉
        data: dict = settings.load()
        data.update(self.calculator.get_state())
        data.update(self.rift.get_state())
        data.update(self.timer.get_state())
        data["tray_on_close"] = self.tray_on_close_var.get()
        data["dark_mode"] = self.dark_var.get()
        data["autostart"] = self.autostart_var.get()
        if data:
            settings.save(data)


def main() -> None:
    # 讓工作列用黑沙小幫手的圖示與身分，不顯示 Python 通用圖示
    # （必須在建立視窗前設定才有效）
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "BDOHelper.Helper"
            )
        except Exception:
            pass
    # 已有一份在跑（例如開機自動啟動後又雙擊）就把舊視窗叫到前面，不開第二份
    if not tray.acquire_single_instance(f"{APP_NAME} · 黑哥們"):
        return
    root = tk.Tk()
    app = App(root)
    root.after(600, app.calculator.refresh_prices)
    root.after(1500, app.check_update)
    root.mainloop()


if __name__ == "__main__":
    main()
