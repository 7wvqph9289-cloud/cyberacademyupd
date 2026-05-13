from django.contrib.auth import get_user_model
from django.db.models import F
from apps.gamification.models import UserStats

User = get_user_model()

def leaderboard_qs(limit=50):
    return (UserStats.objects.select_related("user")
            .order_by(F("xp").desc(), F("level").desc())[:limit])
