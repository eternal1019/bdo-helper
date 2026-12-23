"""系統匣與開機自動啟動模組（Windows 專用，其他平台自動停用）。

- 開機自動啟動：寫入 HKCU 的 Run 登錄機碼，不需要管理員權限。
- 系統匣圖示：用 Win32 Shell_NotifyIcon 原生實作，不需額外套件。
  左鍵點圖示還原視窗，右鍵選單可顯示／隱藏視窗或結束程式。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "BDOHelper"
_MUTEX_HANDLE = None  # 保持參照，程式結束前不能釋放


def acquire_single_instance(window_title: str) -> bool:
    """確保同時只有一個黑沙小幫手在跑。

    開機自動啟動後使用者又雙擊圖示時，不再開第二份（兩份會各彈一次
    龜裂提醒、互相覆蓋存檔），而是把已在跑的那份視窗叫到前面。
    回傳 True 表示這是唯一一份，可以繼續啟動；False 表示已有舊的在跑。
    """
    global _MUTEX_HANDLE
    if not IS_WINDOWS:
        return True
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.GetLastError.restype = wintypes.DWORD
    user32.FindWindowW.restype = wintypes.HWND
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]

    handle = kernel32.CreateMutexW(None, False, "Local\\BDOHelperSingleInstance")
    if not handle:
        return True  # 建不了 mutex 就不擋啟動
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        hwnd = user32.FindWindowW(None, window_title)
        if hwnd:
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE（縮在系統匣時也能叫回來）
            user32.SetForegroundWindow(hwnd)
        kernel32.CloseHandle(handle)
        return False
    _MUTEX_HANDLE = handle
    return True


def autostart_command() -> str:
    """開機時要執行的指令（打包成 exe 時指向 exe，否則用 pythonw 跑 main.py）。"""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    interpreter = pythonw if pythonw.exists() else Path(sys.executable)
    main_py = Path(__file__).resolve().parent / "main.py"
    return f'"{interpreter}" "{main_py}"'


def autostart_enabled() -> bool:
    if not IS_WINDOWS:
        return False
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, APP_NAME)
            return bool(value)
    except OSError:
        return False


def set_autostart(enabled: bool) -> bool:
    """設定或取消開機自動啟動，回傳是否成功。"""
    if not IS_WINDOWS:
        return False
    import winreg

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, autostart_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


class TrayIcon:
    """右下角系統匣圖示。show()/hide() 控制圖示出現與否。"""

    WM_TRAY = 0x0400 + 20  # WM_USER + 20
    ID_OPEN = 1001
    ID_HIDE = 1003
    ID_EXIT = 1002

    def __init__(self, root, on_open, on_exit, on_hide=None, tooltip="黑沙小幫手"):
        self.root = root
        self.on_open = on_open
        self.on_exit = on_exit
        self.on_hide = on_hide
        self.tooltip = tooltip
        self._hwnd = None
        self._nid = None
        self._wndproc = None
        self._class_name = "BDOHelperTrayWindow"
        self.last_error = "" 

    @property
    def available(self) -> bool:
        return IS_WINDOWS

    def show(self) -> bool:
        if not IS_WINDOWS or self._hwnd:
            return bool(self._hwnd)
        try:
            self._create()
            return True
        except Exception as exc:  # 保留錯誤訊息，介面跳出來讓使用者截圖
            self._hwnd = None
            self.last_error = f"{type(exc).__name__}: {exc}"
            return False

    def hide(self) -> None:
        if not IS_WINDOWS or not self._hwnd:
            return
        import ctypes
        from ctypes import wintypes

        shell32 = ctypes.windll.shell32
        user32 = ctypes.windll.user32
        if self._nid is not None:
            shell32.Shell_NotifyIconW(2, ctypes.byref(self._nid))  # NIM_DELETE
            self._nid = None
        user32.DestroyWindow(self._hwnd)
        self._hwnd = None

    def notify(self, title: str, text: str) -> None:
        """在系統匣圖示旁跳出提示氣泡（例如縮小時說明怎麼還原）。"""
        if not IS_WINDOWS or not self._hwnd or self._nid is None:
            return
        import ctypes

        shell32 = ctypes.windll.shell32
        self._nid.uFlags = 0x00000010  # NIF_INFO
        self._nid.szInfoTitle = title
        self._nid.szInfo = text
        self._nid.dwInfoFlags = 0x00000001  # NIIF_INFO
        shell32.Shell_NotifyIconW(1, ctypes.byref(self._nid))  # NIM_MODIFY
        self._nid.uFlags = 0x00000001 | 0x00000002 | 0x00000004

    # ---------------------------------------------------------- Win32 內部
    def _create(self) -> None:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        shell32 = ctypes.windll.shell32
        kernel32 = ctypes.windll.kernel32

        # 明確宣告 64 位元型別，避免 HWND/HINSTANCE 被當 32 位元 int 溢位
        user32.CreateWindowExW.restype = wintypes.HWND
        user32.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
        ]
        user32.RegisterClassW.restype = wintypes.ATOM
        user32.DestroyWindow.argtypes = [wintypes.HWND]
        user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        user32.PostMessageW.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
        ]
        user32.AppendMenuW.argtypes = [
            wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR,
        ]
        user32.DestroyMenu.argtypes = [wintypes.HMENU]
        shell32.Shell_NotifyIconW.restype = wintypes.BOOL
        shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, wintypes.LPVOID]
        user32.LoadIconW.restype = wintypes.HICON
        user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
        user32.DefWindowProcW.restype = ctypes.c_ssize_t
        user32.DefWindowProcW.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
        ]
        kernel32.GetModuleHandleW.restype = wintypes.HMODULE
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]

        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(
            LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
        )

        class WNDCLASS(ctypes.Structure):
            _fields_ = [
                ("style", wintypes.UINT),
                ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int),
                ("hInstance", wintypes.HINSTANCE),
                ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE),
                ("hbrBackground", wintypes.HANDLE),
                ("lpszMenuName", wintypes.LPCWSTR),
                ("lpszClassName", wintypes.LPCWSTR),
            ]

        def wndproc(hwnd, msg, wparam, lparam):
            if msg == self.WM_TRAY:
                if lparam in (0x0202, 0x0203):  # WM_LBUTTONUP / WM_LBUTTONDBLCLK
                    self.root.after(0, self.on_open)
                elif lparam == 0x0205:  # WM_RBUTTONUP
                    self._show_menu(hwnd)
                return 0
            if msg == 0x0111:  # WM_COMMAND
                command = wparam & 0xFFFF
                if command == self.ID_OPEN:
                    self.root.after(0, self.on_open)
                elif command == self.ID_HIDE and self.on_hide:
                    self.root.after(0, self.on_hide)
                elif command == self.ID_EXIT:
                    self.root.after(0, self.on_exit)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        self._wndproc = WNDPROC(wndproc)
        hinstance = kernel32.GetModuleHandleW(None)
        wc = WNDCLASS()
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = hinstance
        wc.lpszClassName = self._class_name
        user32.RegisterClassW(ctypes.byref(wc))

        hwnd = user32.CreateWindowExW(
            0, self._class_name, self.tooltip, 0,
            0, 0, 0, 0, None, None, hinstance, None,
        )
        if not hwnd:
            raise OSError("CreateWindowEx failed")
        self._hwnd = hwnd

        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8),
            ]

        class NOTIFYICONDATA(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("hWnd", wintypes.HWND),
                ("uID", wintypes.UINT),
                ("uFlags", wintypes.UINT),
                ("uCallbackMessage", wintypes.UINT),
                ("hIcon", wintypes.HICON),
                ("szTip", wintypes.WCHAR * 128),
                ("dwState", wintypes.DWORD),
                ("dwStateMask", wintypes.DWORD),
                ("szInfo", wintypes.WCHAR * 256),
                ("uTimeout", wintypes.UINT),
                ("szInfoTitle", wintypes.WCHAR * 64),
                ("dwInfoFlags", wintypes.DWORD),
                ("guidItem", GUID),
                ("hBalloonIcon", wintypes.HICON),
            ]

        nid = NOTIFYICONDATA()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATA)
        nid.hWnd = hwnd
        nid.uID = 1
        nid.uFlags = 0x00000001 | 0x00000002 | 0x00000004  # MESSAGE | ICON | TIP
        nid.uCallbackMessage = self.WM_TRAY
        # 優先用程式附的 icon.ico（金色圓盤黑小人，右下角好分辨）
        from icon_data import ensure_icon

        icon_path = ensure_icon(Path(__file__).resolve().parent)
        if getattr(sys, "frozen", False):
            icon_path = Path(getattr(sys, "_MEIPASS", icon_path.parent)) / "icon.ico"
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.LoadImageW.argtypes = [
            wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
            ctypes.c_int, ctypes.c_int, wintypes.UINT,
        ]
        hicon = user32.LoadImageW(
            None, str(icon_path), 1, 32, 32, 0x00000010  # IMAGE_ICON, LR_LOADFROMFILE
        )
        nid.hIcon = hicon or user32.LoadIconW(
            None, ctypes.cast(32512, wintypes.LPCWSTR)  # IDI_APPLICATION
        )
        nid.szTip = self.tooltip
        if not shell32.Shell_NotifyIconW(0, ctypes.byref(nid)):  # NIM_ADD
            raise OSError("Shell_NotifyIcon failed")
        self._nid = nid

    def _show_menu(self, hwnd) -> None:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        user32.CreatePopupMenu.restype = wintypes.HMENU
        user32.TrackPopupMenu.restype = wintypes.BOOL
        user32.TrackPopupMenu.argtypes = [
            wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, wintypes.HWND, wintypes.LPVOID,
        ]
        menu = user32.CreatePopupMenu()
        user32.AppendMenuW(menu, 0, self.ID_OPEN, "顯示視窗")
        user32.AppendMenuW(menu, 0, self.ID_HIDE, "隱藏視窗（縮小至右下角）")
        user32.AppendMenuW(menu, 0x00000800, 0, None)  # MF_SEPARATOR
        user32.AppendMenuW(menu, 0, self.ID_EXIT, "結束程式")
        point = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        user32.SetForegroundWindow(hwnd)
        # TPM_RETURNCMD：直接回傳使用者點了哪一項，不依賴 WM_COMMAND
        command = user32.TrackPopupMenu(
            menu, 0x0002 | 0x0100, point.x, point.y, 0, hwnd, None
        )
        user32.PostMessageW(hwnd, 0, 0, 0)  # WM_NULL，避免選單點外面不消失
        user32.DestroyMenu(menu)
        if command == self.ID_OPEN:
            self.root.after(0, self.on_open)
        elif command == self.ID_HIDE and self.on_hide:
            self.root.after(0, self.on_hide)
        elif command == self.ID_EXIT:
            self.root.after(0, self.on_exit)
