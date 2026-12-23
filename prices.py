"""啟動時自動抓 bdolytics 台灣區市場價。

bdolytics 道具頁是前端渲染（直接抓 HTML 只有空殼、沒有價格），
所以改打它頁面背後的 tRPC API：market.getMarketItem，
參數 region="TW" 明確指定台灣區，不靠網路位置判定，
也不會抓到別區價格。2026-12-23 實測四種吞噬皆回台服價。
抓不到的項目直接略過，程式沿用上次價格。
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request

ITEM_IDS = {
    "faint": 767102,        # 朦朧的吞噬黑暗的起源
    "origin": 65319,        # 吞噬黑暗的起源
    "refined": 767337,      # 精製的吞噬起源
    "resplendent": 767346,  # 晶瑩吞噬起源
}

_API = "https://bdolytics.com/api/trpc/market.getMarketItem"


def parse_api_price(payload: dict) -> float | None:
    """從 getMarketItem 回應取最新一筆價格（億銀幣）；格式不對回 None。"""
    try:
        levels = payload["result"]["data"]["enhancementLevels"]
        history = levels[0]["history"]
        latest = max(history, key=lambda h: h["time"])
        value = int(latest["price"])
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if value < 10_000_000:  # 吞噬道具都在千萬以上，低於此視為異常
        return None
    return round(value / 100_000_000, 2)


def fetch_tw_prices(timeout: float = 8.0) -> dict[str, float]:
    """抓四種吞噬的台服價（億）；失敗的項目直接略過。"""
    prices: dict[str, float] = {}
    for key, item_id in ITEM_IDS.items():
        query = urllib.parse.urlencode(
            {"input": json.dumps({"region": "TW", "itemId": item_id, "timespan": 1})}
        )
        req = urllib.request.Request(
            f"{_API}?{query}",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
        )
        for _ in range(2):  # 偶爾會回 525，重試一次
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    payload = json.loads(resp.read().decode("utf-8", "ignore"))
                break
            except Exception:
                payload = None
        if payload is None:
            continue
        price = parse_api_price(payload)
        if price:
            prices[key] = price
    return prices
