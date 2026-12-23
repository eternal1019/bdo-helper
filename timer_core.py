"""料理計時器模組：時間計算邏輯（介面在 ui_timer.py）。"""

from __future__ import annotations


def total_seconds(per_craft_seconds: float, count: int) -> float:
    """單次料理秒數 × 製作次數 = 總秒數。"""
    if per_craft_seconds < 0 or count < 0:
        raise ValueError("秒數與次數不能是負數。")
    return round(per_craft_seconds * count, 3)


def format_duration(seconds: float) -> str:
    """把秒數格式化成 H:MM:SS 或 M:SS。"""
    total = max(0, int(round(seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def finish_clock_text(now_hour: int, now_minute: int, seconds: float) -> str:
    """回傳幾點幾分完成（HH:MM），跨日自動進位只顯示時刻。"""
    total_minutes = now_hour * 60 + now_minute + int(seconds // 60)
    return f"{(total_minutes // 60) % 24:02d}:{total_minutes % 60:02d}"
