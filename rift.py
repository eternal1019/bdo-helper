"""黑暗龜裂 (Dark Rift) reminder logic.

Mechanics (2025+ official guide): 6 bosses; each reappears 120 hours
(5 days) after being defeated; a spawned boss starts at level 5 and
loses 1 level every 24 hours (minimum level 1); it does not despawn.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

RESPAWN = timedelta(hours=120)
BOSSES = ["紅鼻子", "貝克", "摩斯肯", "羅裴爾", "裴里得", "阿希布獅鷲獸"]


@dataclass
class RiftStatus:
    boss: str
    last_killed: datetime | None
    next_spawn: datetime | None
    spawned: bool          # boss is up now (or never recorded)
    level: int | None      # current level when spawned
    remaining: timedelta | None  # time until spawn when waiting


def status(boss: str, last_killed: datetime | None, now: datetime) -> RiftStatus:
    if last_killed is None:
        return RiftStatus(boss, None, None, True, None, None)
    spawn = last_killed + RESPAWN
    if now >= spawn:
        days = (now - spawn).days
        level = max(1, 5 - days)
        return RiftStatus(boss, last_killed, spawn, True, level, None)
    return RiftStatus(boss, last_killed, spawn, False, None, spawn - now)


def due_reminders(
    killed: dict[str, datetime | None],
    notified: set[str],
    now: datetime,
    delay: timedelta,
) -> tuple[list[RiftStatus], set[str]]:
    """Bosses whose post-spawn reminder is due and not yet sent.

    Returns (due, notified) where notified is pruned to the current
    spawn cycle of each recorded boss, so persisting it across restarts
    sends each spawn's reminder exactly once (and old keys don't pile up).
    """
    due: list[RiftStatus] = []
    current: set[str] = set()
    for boss in BOSSES:
        last = killed.get(boss)
        if last is None:
            continue
        s = status(boss, last, now)
        key = f"{boss}@{s.next_spawn.isoformat()}"
        if key in notified:
            current.add(key)
        elif s.spawned and now >= s.next_spawn + delay:
            due.append(s)
            current.add(key)
    return due, current


def format_remaining(delta: timedelta) -> str:
    total_minutes = int(delta.total_seconds() // 60)
    days, rem = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(rem, 60)
    if days:
        return f"{days} 天 {hours} 小時 {minutes} 分"
    if hours:
        return f"{hours} 小時 {minutes} 分"
    return f"{minutes} 分"
