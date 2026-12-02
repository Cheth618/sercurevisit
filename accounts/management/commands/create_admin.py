
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from accounts.models import UserProfile


class Command(BaseCommand):
    help = "Create the production admin account if it does not exist"

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

        if not all([username, email, password]):
            raise CommandError("Admin environment variables are missing.")

        User = get_user_model()

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "is_staff": True,
                "is_superuser": True,
            },
        )

        if created:
            user.set_password(password)
            user.save()
            self.stdout.write("Admin account created.")
        else:
            user.is_staff = True
            user.is_superuser = True
            user.email = email
            user.save()

            self.stdout.write("Existing admin account verified.")

        UserProfile.objects.update_or_create(
            user=user,
            defaults={"role": UserProfile.ADMIN},
        )

        self.stdout.write(
            self.style.SUCCESS("Production Admin is ready!")
        )
