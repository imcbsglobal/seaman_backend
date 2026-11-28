# Generated migration to add FinancialYearSetup model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0008_rename_client_to_company'),
    ]

    operations = [
        migrations.CreateModel(
            name='FinancialYearSetup',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('client_id', models.CharField(db_index=True, max_length=50)),
                ('f_from_date', models.DateField()),
                ('f_to_date', models.DateField()),
                ('fy_code', models.CharField(max_length=30)),
                ('status', models.CharField(choices=[('ACTIVE', 'Active'), ('INACTIVE', 'Inactive')], default='ACTIVE', max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name_plural': 'financial year setups',
                'ordering': ['-f_from_date'],
            },
        ),
        migrations.AlterUniqueTogether(
            name='financialyearsetup',
            unique_together={('client_id', 'fy_code')},
        ),
    ]
