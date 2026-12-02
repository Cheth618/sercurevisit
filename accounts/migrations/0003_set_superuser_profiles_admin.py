from django.conf import settings
from django.db import migrations


def set_superuser_profiles_admin(apps, schema_editor):
    UserProfile = apps.get_model('accounts', 'UserProfile')
    app_label, model_name = settings.AUTH_USER_MODEL.split('.')
    User = apps.get_model(app_label, model_name)
    superuser_ids = User.objects.filter(is_superuser=True).values_list('pk', flat=True)
    UserProfile.objects.filter(user_id__in=superuser_ids).update(role='ADMIN')


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0002_alter_userprofile_role'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(set_superuser_profiles_admin, migrations.RunPython.noop),
    ]
