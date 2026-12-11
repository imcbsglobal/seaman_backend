# Generated migration for UserPermission model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0012_logintoken_is_valid_alter_logintoken_client_id_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='UserPermission',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('client_id', models.CharField(db_index=True, max_length=50)),
                ('username', models.CharField(db_index=True, max_length=150)),
                ('menu', models.CharField(choices=[('dashboard', 'Dashboard'), ('seaexport', 'Sea Export'), ('seaexport.quotation', 'Sea Export - Quotation'), ('seaexport.booking', 'Sea Export - Booking'), ('master', 'Master'), ('master.customer', 'Master - Customer'), ('master.user', 'Master - User'), ('master.currency', 'Master - Currency'), ('master.tax', 'Master - Tax'), ('master.billingitem', 'Master - Billing Item'), ('master.vessel', 'Master - Vessel'), ('master.location', 'Master - Location'), ('master.unit', 'Master - Unit'), ('master.port', 'Master - Port'), ('master.airport', 'Master - Airport'), ('master.flight', 'Master - Flight'), ('master.cargosize', 'Master - Cargo Size'), ('master.cargotype', 'Master - Cargo Type'), ('master.line', 'Master - Line'), ('report', 'Report'), ('report.quotation', 'Report - Quotation')], max_length=50)),
                ('allowed', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.AddIndex(
            model_name='userpermission',
            index=models.Index(fields=['client_id', 'username'], name='accounts_us_client__idx'),
        ),
        migrations.AddIndex(
            model_name='userpermission',
            index=models.Index(fields=['client_id', 'username', 'allowed'], name='accounts_us_client__allowed_idx'),
        ),
        migrations.AlterUniqueTogether(
            name='userpermission',
            unique_together={('client_id', 'username', 'menu')},
        ),
    ]
