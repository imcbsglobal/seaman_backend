# Generated migration to update Tax and Currency models with central API fields

from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('masters', '0002_airport_billingitem_cargosize_cargotype_customer_and_more'),
    ]

    operations = [
        # Update Currency model
        migrations.AlterField(
            model_name='currency',
            name='code',
            field=models.CharField(max_length=10, unique=True),
        ),
        migrations.AddField(
            model_name='currency',
            name='central_id',
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='currency',
            name='updated_at',
            field=models.DateTimeField(auto_now=True),
        ),
        
        # Update Tax model - Remove old fields
        migrations.RemoveField(
            model_name='tax',
            name='is_active',
        ),
        migrations.RemoveField(
            model_name='tax',
            name='rate',
        ),
        
        # Update Tax model - Add new fields
        migrations.AddField(
            model_name='tax',
            name='code',
            field=models.CharField(max_length=20, default=''),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='tax',
            name='cal_method',
            field=models.CharField(
                choices=[('PERCENTAGE', 'Percentage'), ('FIXED', 'Fixed Amount')],
                default='PERCENTAGE',
                max_length=50,
            ),
        ),
        migrations.AddField(
            model_name='tax',
            name='central_id',
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='tax',
            name='cgst',
            field=models.DecimalField(
                decimal_places=2,
                default=0,
                max_digits=5,
                validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)],
                help_text='Central GST component',
            ),
        ),
        migrations.AddField(
            model_name='tax',
            name='gst',
            field=models.DecimalField(
                decimal_places=2,
                default=0,
                max_digits=5,
                validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)],
                help_text='Total GST rate',
            ),
        ),
        migrations.AddField(
            model_name='tax',
            name='igst',
            field=models.DecimalField(
                decimal_places=2,
                default=0,
                max_digits=5,
                validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)],
                help_text='Integrated GST component',
            ),
        ),
        migrations.AddField(
            model_name='tax',
            name='sgst',
            field=models.DecimalField(
                decimal_places=2,
                default=0,
                max_digits=5,
                validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(100)],
                help_text='State GST component',
            ),
        ),
        migrations.AddField(
            model_name='tax',
            name='status',
            field=models.CharField(
                choices=[('ACTIVE', 'Active'), ('INACTIVE', 'Inactive')],
                default='ACTIVE',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='tax',
            name='tax_type',
            field=models.CharField(
                blank=True,
                choices=[('GST', 'GST'), ('VAT', 'VAT'), ('HST', 'HST'), ('PST', 'PST'), ('OTHER', 'Other')],
                default='GST',
                max_length=50,
            ),
        ),
        migrations.AddField(
            model_name='tax',
            name='updated_at',
            field=models.DateTimeField(auto_now=True),
        ),
        
        # Update Tax model metadata
        migrations.AlterField(
            model_name='tax',
            name='description',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AlterUniqueTogether(
            name='tax',
            unique_together={('client_id', 'code')},
        ),
    ]
