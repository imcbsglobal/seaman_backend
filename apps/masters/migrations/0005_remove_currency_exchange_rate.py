# Generated migration to remove exchange_rate field from Currency model

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('masters', '0004_update_currency_central_api'),
    ]

    operations = [
        # Remove exchange_rate field
        migrations.RemoveField(
            model_name='currency',
            name='exchange_rate',
        ),
    ]
