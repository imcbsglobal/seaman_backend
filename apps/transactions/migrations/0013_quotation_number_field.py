# Generated migration to add quotation_number field

from django.db import migrations, models


def populate_quotation_numbers(apps, schema_editor):
    """Populate quotation_number for existing records"""
    Quotation = apps.get_model('transactions', 'Quotation')
    
    # Group quotations by month and assign sequential numbers
    quotations_by_month = {}
    
    for quotation in Quotation.objects.all().order_by('created_at'):
        # Get year and month from the quotation date
        year_month = quotation.date.strftime("%y%m")
        
        # Initialize counter for this month if not exists
        if year_month not in quotations_by_month:
            quotations_by_month[year_month] = 0
        
        # Increment and generate number
        quotations_by_month[year_month] += 1
        seq_number = str(quotations_by_month[year_month]).zfill(3)
        
        # Set quotation number
        quotation.quotation_number = f"SM{year_month}-{seq_number}"
        quotation.save(update_fields=['quotation_number'])


class Migration(migrations.Migration):

    dependencies = [
        ("transactions", "0012_remove_quotationlineitem_transaction_quotati_d40a1e_idx"),
    ]

    operations = [
        # Add field without constraints
        migrations.AddField(
            model_name="quotation",
            name="quotation_number",
            field=models.CharField(
                max_length=50,
                editable=False,
                null=True,
                blank=True
            ),
        ),
        # Populate data
        migrations.RunPython(populate_quotation_numbers),
        # Add constraints after data is populated
        migrations.AlterField(
            model_name="quotation",
            name="quotation_number",
            field=models.CharField(
                max_length=50,
                editable=False,
                unique=True,
                db_index=True
            ),
        ),
    ]
