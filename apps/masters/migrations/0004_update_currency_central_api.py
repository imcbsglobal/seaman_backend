# Generated migration to update Currency model with central API fields

from django.db import migrations, models
import django.core.validators
from decimal import Decimal


class Migration(migrations.Migration):

    dependencies = [
        ('masters', '0003_update_tax_currency_central_api'),
    ]

    operations = [
        # Update Currency model - Remove unique constraint on code
        migrations.AlterField(
            model_name='currency',
            name='code',
            field=models.CharField(max_length=20),
        ),
        
        # Add status field (from central API)
        migrations.AddField(
            model_name='currency',
            name='status',
            field=models.CharField(
                choices=[('ACTIVE', 'Active'), ('INACTIVE', 'Inactive')],
                default='ACTIVE',
                max_length=20,
            ),
        ),
        
        # Make exchange_rate optional (not required by central API)
        migrations.AlterField(
            model_name='currency',
            name='exchange_rate',
            field=models.DecimalField(
                blank=True,
                decimal_places=4,
                default=1,
                max_digits=14,
                null=True,
                validators=[django.core.validators.MinValueValidator(Decimal('0.0001'))],
            ),
        ),
    ]
