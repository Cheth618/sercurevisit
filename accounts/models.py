from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    ADMIN = 'ADMIN'
    RECEPTIONIST = 'RECEPTIONIST'
    ROLES = [(ADMIN, 'Administrator'), (RECEPTIONIST, 'Receptionist')]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLES, default=RECEPTIONIST)
    image = models.ImageField(upload_to='profile_images/', blank=True)

    def __str__(self):
        return f'{self.user.username} — {self.get_role_display()}'
