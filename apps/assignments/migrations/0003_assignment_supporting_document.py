from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('assignments', '0002_assignment_return_condition_accessories'),
    ]

    operations = [
        migrations.AddField(
            model_name='assignment',
            name='supporting_document',
            field=models.FileField(blank=True, null=True, upload_to='assignment_returns/'),
        ),
    ]
