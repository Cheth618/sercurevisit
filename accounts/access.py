from django.urls import reverse

from .models import UserProfile


def role_for_user(user):
    """Superusers retain full application Admin access regardless of profile data."""
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return UserProfile.ADMIN
    profile = getattr(user, 'profile', None)
    return profile.role if profile and profile.role in dict(UserProfile.ROLES) else None


def dashboard_url_for(user):
    return reverse('visitor_analytics' if role_for_user(user) == UserProfile.ADMIN else 'receptionist_dashboard')
