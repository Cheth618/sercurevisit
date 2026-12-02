from django.db import migrations, models


def copy_host_usernames(apps, schema_editor):
    Visitor = apps.get_model('visitors', 'Visitor')
    for visitor in Visitor.objects.select_related('host').iterator():
        visitor.host_name = visitor.host.username
        visitor.save(update_fields=['host_name'])


class Migration(migrations.Migration):

    dependencies = [
        ('visitors', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='visitor',
            name='host_name',
            field=models.CharField(blank=True, max_length=150),
        ),
        migrations.RunPython(copy_host_usernames, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='visitor',
            name='host',
        ),
        migrations.RenameField(
            model_name='visitor',
            old_name='host_name',
            new_name='host',
        ),
        migrations.AlterField(
            model_name='visitor',
            name='host',
            field=models.CharField(max_length=150),
        ),
    ]
