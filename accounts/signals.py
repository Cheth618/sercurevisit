from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import UserProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def profile_for_user(sender, instance, created, **kwargs):
    UserProfile.objects.get_or_create(
        user=instance,
        defaults={'role': UserProfile.ADMIN if instance.is_superuser else UserProfile.RECEPTIONIST},
    )
