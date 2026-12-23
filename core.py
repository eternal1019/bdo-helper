"""Core logic for the Black Desert devour failstack calculator (Windows version).

Gain tables are the 2025-02-20 (Origin / Faint), 2025-04-04 ([Event] Dim)
and 2026-02-26 (Refined) values. Prices are in units of 100M silver (億).
"""

from __future__ import annotations

from dataclasses import dataclass

# (min_stack, max_stack, gain)
GainTable = list[tuple[int, int, int]]


@dataclass(frozen=True)
class Item:
    key: str
    name: str
    min_stack: int
    cap: int
    table: GainTable
    default_price: float  # 億銀幣
    note: str = ""
    marketable: bool = True  # False = 只能用持有數量，不能上交易所買

    def gain_at(self, stack: int) -> int | None:
        if stack < self.min_stack or stack >= self.cap:
            return None
        for lo, hi, gain in self.table:
            if lo <= stack <= hi:
                return gain
        return None


ITEMS: list[Item] = [
    Item(
        "dim", "[活動]微弱的吞噬黑暗的起源", 100, 300,
        [(100, 104, 6), (105, 116, 5), (117, 136, 4),
         (137, 167, 3), (168, 209, 2), (210, 299, 1)],
        0.0, "活動道具，只能吃持有數量",
        marketable=False,
    ),
    Item(
        "faint", "朦朧的吞噬黑暗的起源", 100, 300,
        [(100, 104, 13), (105, 109, 12), (110, 117, 11), (118, 124, 10),
         (125, 134, 9), (135, 146, 8), (147, 163, 7), (164, 179, 6),
         (180, 205, 5), (206, 228, 4), (229, 267, 3), (268, 298, 2),
         (299, 299, 1)],
        5.4, "晨曦之國怪物掉落",
    ),
    Item(
        "origin", "吞噬黑暗的起源", 100, 300,
        [(100, 101, 26), (102, 105, 25), (106, 108, 24), (109, 111, 23),
         (112, 115, 22), (116, 119, 21), (120, 124, 20), (125, 129, 19),
         (130, 135, 18), (136, 141, 17), (142, 148, 16), (149, 156, 15),
         (157, 165, 14), (166, 175, 13), (176, 187, 12), (188, 196, 11),
         (197, 206, 10), (207, 217, 9), (218, 235, 8), (236, 254, 7),
         (255, 269, 6), (270, 291, 5), (292, 296, 4), (297, 297, 3),
         (298, 298, 2), (299, 299, 1)],
        10.8, "烏魯基塔掉落",
    ),
    Item(
        "refined", "精製的吞噬起源（精緻吞噬）", 100, 300,
        [(100, 101, 52), (102, 105, 50), (106, 108, 48), (109, 111, 46),
         (112, 115, 44), (116, 119, 42), (120, 124, 40), (125, 129, 38),
         (130, 135, 36), (136, 141, 34), (142, 148, 32), (149, 156, 30),
         (157, 165, 28), (166, 175, 26), (176, 187, 24), (188, 196, 22),
         (197, 206, 20), (207, 217, 18), (218, 235, 16), (236, 254, 14),
         (255, 269, 12), (270, 290, 10), (291, 291, 9), (292, 292, 8),
         (293, 293, 7), (294, 294, 6), (295, 295, 5), (296, 296, 4),
         (297, 297, 3), (298, 298, 2), (299, 299, 1)],
        21.6, "2026-02 新增，最高階獵場掉落",
    ),
    Item(
        "resplendent", "晶瑩吞噬起源", 300, 350,
        [(300, 349, 1)],
        16.2, "血之祭壇獎勵",
    ),
]

ITEM_BY_KEY = {item.key: item for item in ITEMS}


@dataclass
class Step:
    item_key: str
    item_name: str
    from_stack: int
    gain: int
    to_stack: int
    cash_cost: float      # 億，實際要花的錢（持有品以 0 計時為 0）
    market_cost: float    # 億，以市價計算的價值


@dataclass
class Solution:
    steps: list[Step]
    counts: dict[str, int]
    cash_total: float
    market_total: float
    final_stack: int


def _validate(current: int, target: int) -> None:
    if target <= current:
        raise ValueError("目標層數必須大於目前層數。")
    if target > 350:
        raise ValueError("吞噬道具最高只能吃到 350 層，目標請設 350 以下。")
    if current < 100:
        raise ValueError(
            "吞噬道具需要基礎疊層至少 100 層才能使用"
            "（巴爾克斯的呼喊與冒險日記不計入），請先用其他方式疊到 100。"
        )


def solve(
    current: int,
    target: int,
    prices: dict[str, float],
    owned: dict[str, int] | None = None,
    owned_free: bool = True,
    allowed: set[str] | None = None,
) -> Solution | None:
    """Cheapest combination (dynamic programming over stack values).

    Owned copies cost 0 cash when owned_free is True; beyond the owned
    count the market price applies. Returns None when unreachable with
    the allowed items.
    """
    _validate(current, target)
    owned = owned or {}
    items = [i for i in ITEMS if allowed is None or i.key in allowed]

    # state per stack: list of (cash, counts_tuple, steps) kept Pareto-optimal
    # counts_tuple is aligned with ITEMS order.
    index = {item.key: n for n, item in enumerate(ITEMS)}
    empty = tuple(0 for _ in ITEMS)
    frontier: dict[int, list[tuple[float, tuple[int, ...], list[Step]]]] = {
        current: [(0.0, empty, [])]
    }

    def dominated(states, cash, counts):
        for c, k, _ in states:
            if c <= cash and all(a <= b for a, b in zip(k, counts)):
                return True
        return False

    for stack in range(current, target):
        states = frontier.get(stack)
        if not states:
            continue
        for cash, counts, steps in states:
            for item in items:
                gain = item.gain_at(stack)
                if gain is None:
                    continue
                to_stack = min(stack + gain, item.cap)
                if to_stack <= stack:
                    continue
                used = counts[index[item.key]]
                if not item.marketable and used >= owned.get(item.key, 0):
                    continue  # 活動道具買不到，只能吃持有的
                price = prices.get(item.key, item.default_price)
                cash_cost = 0.0 if (owned_free and used < owned.get(item.key, 0)) else price
                new_counts = list(counts)
                new_counts[index[item.key]] += 1
                new_counts_t = tuple(new_counts)
                new_cash = cash + cash_cost
                bucket = frontier.setdefault(to_stack, [])
                if dominated(bucket, new_cash, new_counts_t):
                    continue
                # drop states the new one dominates
                bucket[:] = [
                    s for s in bucket
                    if not (new_cash <= s[0] and all(a <= b for a, b in zip(new_counts_t, s[1])))
                ]
                bucket.append((
                    new_cash,
                    new_counts_t,
                    steps + [Step(item.key, item.name, stack, to_stack - stack,
                                  to_stack, cash_cost, price)],
                ))
                if len(bucket) > 300:  # safety valve, keep cheapest states
                    bucket.sort(key=lambda s: s[0])
                    del bucket[300:]

    best: tuple[float, tuple[int, ...], list[Step], int] | None = None
    for stack in range(target, 351):
        for cash, counts, steps in frontier.get(stack, []):
            if best is None or cash < best[0]:
                best = (cash, counts, steps, stack)
    if best is None:
        return None
    cash, counts, steps, final = best
    return Solution(
        steps=steps,
        counts={ITEMS[n].key: c for n, c in enumerate(counts) if c},
        cash_total=cash,
        market_total=sum(s.market_cost for s in steps),
        final_stack=final,
    )


def single_item_solutions(
    current: int,
    target: int,
    prices: dict[str, float],
    owned: dict[str, int] | None = None,
    owned_free: bool = True,
) -> dict[str, Solution | None]:
    """What it would cost using only one kind of item (for comparison)."""
    return {
        item.key: solve(current, target, prices, owned, owned_free, allowed={item.key})
        for item in ITEMS
    }
