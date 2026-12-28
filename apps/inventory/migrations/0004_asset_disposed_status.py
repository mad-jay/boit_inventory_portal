from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0003_servicerecord_warrantyclaim'),
    ]

    operations = [
        migrations.AlterField(
            model_name='asset',
            name='status',
            field=models.CharField(
                choices=[
                    ('AVAILABLE', 'Available'),
                    ('ASSIGNED', 'Assigned'),
                    ('MAINTENANCE', 'Maintenance'),
                    ('RETIRED', 'Retired'),
                    ('DISPOSED', 'Disposed'),
                    ('LOST', 'Lost'),
                ],
                default='AVAILABLE',
                max_length=20,
            ),
        ),
    ]
