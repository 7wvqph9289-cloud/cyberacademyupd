from __future__ import annotations

from dataclasses import dataclass
from django.db import transaction
from django.db.models import Sum

from apps.gamification.models import Badge, UserBadge, UserStats, XPEvent


@dataclass(frozen=True)
class LevelPolicy:
    """
    Level саясаты (linear):
    - step = 100 болса: 0..99 XP => Lv1, 100..199 => Lv2, т.с.с.
    """
    step: int = 100

    # ✅ backward-compatible: кей кодтар base/growth қолдануы мүмкін
    @property
    def base(self) -> int:
        return self.step

    @property
    def growth(self) -> int:
        return self.step

    def level_for_xp(self, xp: int) -> int:
        xp = max(0, int(xp))
        return max(1, (xp // self.step) + 1)

    def current_level_start_xp(self, level: int) -> int:
        level = max(1, int(level))
        return (level - 1) * self.step

    def next_level_xp(self, level: int) -> int:
        level = max(1, int(level))
        return level * self.step

    def progress_to_next_percent(self, xp: int) -> int:
        xp = max(0, int(xp))
        level = self.level_for_xp(xp)
        start = self.current_level_start_xp(level)
        end = self.next_level_xp(level)
        den = max(1, end - start)
        pct = int(((xp - start) / den) * 100)
        return max(0, min(100, pct))


LEVEL_POLICY = LevelPolicy(step=100)


@transaction.atomic
def ensure_stats(user) -> UserStats:
    stats, _ = UserStats.objects.select_for_update().get_or_create(user=user)
    return stats


@transaction.atomic
def _recalc_and_save_stats(*, user) -> UserStats:
    stats = ensure_stats(user)

    total = XPEvent.objects.filter(user=user).aggregate(s=Sum("amount"))["s"] or 0
    total = int(total)

    stats.xp = total
    stats.level = LEVEL_POLICY.level_for_xp(total)
    stats.save(update_fields=["xp", "level"])

    _award_badges_for_user(user=user, xp=total)
    return stats


@transaction.atomic
def award_xp_once(*, user, source: str, ref: str, amount: int) -> bool:
    """
    XP-ты бір рет қана береді (idempotent).
    Бір user+source+ref тек 1 рет жазылады.

    Қайта шақырылса — False қайтарады.
    """
    if not getattr(user, "is_authenticated", False):
        return False

    _, created = XPEvent.objects.get_or_create(
        user=user,
        source=str(source),
        ref=str(ref),
        defaults={"amount": int(amount)},
    )
    if not created:
        return False

    _recalc_and_save_stats(user=user)
    return True


@transaction.atomic
def recompute_stats(*, user) -> UserStats:
    """
    Барлық XPEvent бойынша stats-ты қайта есептейді.
    """
    return _recalc_and_save_stats(user=user)


# -------------------------
# Backward-compatible wrappers
# -------------------------

def award_xp(*, user, amount: int, reason: str = "manual") -> bool:
    """
    Ескі код award_xp(...) шақырса сынбасын.
    """
    return award_xp_once(
        user=user,
        source=XPEvent.Source.ADMIN,
        ref=f"award:{reason}",
        amount=int(amount),
    )


def add_activity_xp(*, user, xp_delta: int, ref: str = "activity") -> bool:
    """
    Ескі кодтағы add_activity_xp(...) орнына.

    ⚠️ Маңызды:
    - ref өзгермесе, бұл XP бір рет қана беріледі.
    - Егер күн сайын бергің келсе: ref=f"activity:{YYYYMMDD}"
    - Егер әр әрекетке бергің келсе: ref=f"activity:{action_id}"
    """
    return award_xp_once(
        user=user,
        source=XPEvent.Source.ADMIN,
        ref=str(ref),
        amount=int(xp_delta),
    )


# -------------------------
# Badges
# -------------------------

def _award_badges_for_user(*, user, xp: int) -> None:
    eligible = Badge.objects.filter(xp_threshold__lte=int(xp))
    for b in eligible:
        UserBadge.objects.get_or_create(user=user, badge=b)
