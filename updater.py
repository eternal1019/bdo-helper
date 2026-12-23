"""自動更新：啟動時檢查 GitHub 公開倉庫的版本，有新版就下載覆蓋並重新啟動。

更新來源：https://raw.githubusercontent.com/eternal1019/bdo-helper/main/version.json
格式：{"version": "2026.12.23.2", "notes": "更新說明", "files": ["main.py", ...]}
程式比對版本號，較新就跳出詢問；使用者按是就逐檔下載覆蓋（圖示等二進位檔
沿用初次安裝的版本），完成後自動重新啟動。設定與龜裂紀錄存在 %APPDATA%，
不受更新影響。
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request

VERSION = "2026.12.23.5"
UPDATE_URL = "https://raw.githubusercontent.com/eternal1019/bdo-helper/main/version.json"
RAW_BASE = "https://raw.githubusercontent.com/eternal1019/bdo-helper/main/"


def _version_tuple(v: str) -> tuple[int, ...]:
    parts = []
    for piece in v.strip().split("."):
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def is_newer(remote: str, local: str = VERSION) -> bool:
    return _version_tuple(remote) > _version_tuple(local)


def check_for_update(url: str = UPDATE_URL, timeout: float = 8.0) -> dict | None:
    """回傳新版資訊 dict；沒有新版或檢查失敗回傳 None。"""
    try:
        import time

        bust = f"{url}?t={int(time.time())}"  # 繞過 GitHub raw 的 5 分鐘快取
        req = urllib.request.Request(bust, headers={"User-Agent": "BDOHelper"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            info = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    if info.get("version") and info.get("files") and is_newer(info["version"]):
        return info
    return None


def download_and_apply(info: dict, app_dir: str) -> None:
    """依 version.json 的 files 清單逐檔下載覆蓋；任一檔失敗就中止並拋出。"""
    from urllib.parse import quote

    staged: list[tuple[str, bytes]] = []
    for rel in info["files"]:
        if rel.startswith("..") or os.path.isabs(rel):
            continue
        import time

        url = RAW_BASE + quote(rel) + f"?t={int(time.time())}"
        req = urllib.request.Request(url, headers={"User-Agent": "BDOHelper"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            staged.append((rel, resp.read()))
    for rel, data in staged:
        dest = os.path.join(app_dir, rel)
        os.makedirs(os.path.dirname(dest) or app_dir, exist_ok=True)
        with open(dest, "wb") as out:
            out.write(data)


def restart_app(app_dir: str) -> None:
    """啟動新版後結束目前程序（單一執行鎖會隨程序結束釋放）。"""
    import subprocess
    import time

    pythonw = sys.executable.replace("python.exe", "pythonw.exe")
    subprocess.Popen(
        [pythonw, "-c",
         "import time, subprocess, sys; time.sleep(1.5); "
         "subprocess.Popen([sys.executable, 'main.py'], cwd=sys.argv[1])",
         app_dir],
        cwd=app_dir,
    )
    time.sleep(0.2)
    os._exit(0)
