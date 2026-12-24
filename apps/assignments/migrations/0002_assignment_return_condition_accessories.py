from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('assignments', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='assignment',
            name='return_condition',
            field=models.CharField(blank=True, choices=[('GOOD', 'Good condition'), ('DAMAGED', 'Damaged'), ('NOT_WORKING', 'Not working')], max_length=20),
        ),
        migrations.AddField(
            model_name='assignment',
            name='return_condition_notes',
            field=models.TextField(blank=True),
        ),
        migrations.CreateModel(
            name='AssignmentAccessory',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150)),
                ('returned', models.BooleanField(default=False)),
                ('assignment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='accessories', to='assignments.assignment')),
            ],
            options={'ordering': ['id']},
        ),
    ]
