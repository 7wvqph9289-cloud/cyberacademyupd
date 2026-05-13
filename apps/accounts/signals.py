from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.models import Profile
from apps.gamification.models import UserStats

User = get_user_model()


@receiver(post_save, sender=User)
def ensure_user_profile_and_stats(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
        UserStats.objects.create(user=instance)
