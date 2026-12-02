from django.contrib.sessions.models import Session
from django.contrib.staticfiles.management.commands.runserver import Command as StaticFilesRunserverCommand


class Command(StaticFilesRunserverCommand):
    def inner_run(self, *args, **options):
        Session.objects.all().delete()
        return super().inner_run(*args, **options)
