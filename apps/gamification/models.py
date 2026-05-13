from django.conf import settings
from django.db import models

User = settings.AUTH_USER_MODEL


class UserStats(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="stats")
    xp = models.PositiveIntegerField(default=0)
    level = models.PositiveIntegerField(default=1)
    streak_days = models.PositiveIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)

    def __str__(self) -> str:
        return f"{self.user} | XP: {self.xp} | Lvl: {self.level}"


class XPEvent(models.Model):
    """
    XP source of truth: әр XP беру — бір оқиға (транзакция).
    Бір user+source+ref бір рет қана жазылады (idempotent).
    """

    class Source(models.TextChoices):
        LESSON_COMPLETE = "lesson_complete", "Lesson complete"
        QUIZ_PASS = "quiz_pass", "Quiz pass"
        GAME = "game", "Game"
        ADMIN = "admin", "Admin"

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="xp_events")
    source = models.CharField(max_length=32, choices=Source.choices)
    ref = models.CharField(max_length=64)  # мыс: "lesson:12" / "quiz:5" / "phish:p3"
    amount = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "source", "ref"], name="uniq_xp_event_user_source_ref")
        ]
        indexes = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["user", "source"]),
        ]

    def __str__(self) -> str:
        return f"{self.user} | {self.source} | {self.ref} | {self.amount}"


class Badge(models.Model):
    code = models.CharField(max_length=60, unique=True)
    title = models.CharField(max_length=120)
    description = models.CharField(max_length=220, blank=True)
    xp_threshold = models.PositiveIntegerField(default=0)

    def __str__(self) -> str:
        return self.title


class UserBadge(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="badges")
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name="awards")
    awarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "badge")]
        indexes = [
            models.Index(fields=["user", "awarded_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.user} → {self.badge.code}"
