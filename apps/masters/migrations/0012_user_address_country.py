# Generated migration for User address and country fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('masters', '0011_customer_email'),
    ]

    operations = [
        migrations.AddField(
            model_name='user',
            name='address',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name='user',
            name='country',
            field=models.CharField(blank=True, max_length=100),
        ),
    ]
