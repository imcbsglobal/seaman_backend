# Generated migration to remove department and update role choices

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('masters', '0012_user_address_country'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='user',
            name='department',
        ),
        migrations.AlterField(
            model_name='user',
            name='role',
            field=models.CharField(
                choices=[('user', 'User'), ('admin', 'Admin')],
                default='user',
                max_length=50
            ),
        ),
    ]
