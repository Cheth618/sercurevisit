from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('visitors', '0004_visitor_created_by_alter_visitor_status_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='visitor',
            name='status',
            field=models.CharField(
                choices=[
                    ('EXPECTED', 'Expected'),
                    ('CHECKED_IN', 'Inside'),
                    ('CHECKED_OUT', 'Checked Out'),
                    ('CANCELLED', 'Cancelled'),
                ],
                default='EXPECTED',
                max_length=20,
            ),
        ),
    ]
