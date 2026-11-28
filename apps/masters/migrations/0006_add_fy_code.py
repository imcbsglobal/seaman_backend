# Generated migration to add fy_code field to all master tables

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('masters', '0005_remove_currency_exchange_rate'),
    ]

    operations = [
        # Add fy_code to Currency
        migrations.AddField(
            model_name='currency',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Tax
        migrations.AddField(
            model_name='tax',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to BillingItem
        migrations.AddField(
            model_name='billingitem',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Vessel
        migrations.AddField(
            model_name='vessel',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Location
        migrations.AddField(
            model_name='location',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Unit
        migrations.AddField(
            model_name='unit',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Port
        migrations.AddField(
            model_name='port',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Airport
        migrations.AddField(
            model_name='airport',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Flight
        migrations.AddField(
            model_name='flight',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to CargoSize
        migrations.AddField(
            model_name='cargosize',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to CargoType
        migrations.AddField(
            model_name='cargotype',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Line
        migrations.AddField(
            model_name='line',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add fy_code to Customer
        migrations.AddField(
            model_name='customer',
            name='fy_code',
            field=models.CharField(blank=True, default='', max_length=30),
        ),
        
        # Add new unique constraints with fy_code for Currency
        migrations.AddConstraint(
            model_name='currency',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_currency_client_code_fy_uniq'),
        ),
        
        # Add new unique constraints with fy_code for Tax
        migrations.AddConstraint(
            model_name='tax',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_tax_client_code_fy_uniq'),
        ),
        
        # Add new unique constraints with fy_code for all MasterBase subclasses
        migrations.AddConstraint(
            model_name='billingitem',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_billingitem_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='vessel',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_vessel_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='location',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_location_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='unit',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_unit_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='port',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_port_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='airport',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_airport_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='flight',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_flight_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='cargosize',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_cargosize_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='cargotype',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_cargotype_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='line',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_line_client_code_fy_uniq'),
        ),
        migrations.AddConstraint(
            model_name='customer',
            constraint=models.UniqueConstraint(fields=['client_id', 'code', 'fy_code'], name='masters_customer_client_code_fy_uniq'),
        ),
    ]
