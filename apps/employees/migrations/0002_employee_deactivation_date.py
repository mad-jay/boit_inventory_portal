from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('employees', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='employee',
            name='deactivation_date',
            field=models.DateField(blank=True, help_text='Employee remains active through this date.', null=True),
        ),
    ]
