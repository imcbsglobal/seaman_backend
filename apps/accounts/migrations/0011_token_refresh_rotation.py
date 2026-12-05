# Generated migration for token refresh rotation

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0010_financialyearsetup_status'),
    ]

    operations = [
        migrations.AddField(
            model_name='logintoken',
            name='token_type',
            field=models.CharField(
                choices=[('access', 'Access Token'), ('refresh', 'Refresh Token')],
                default='access',
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='logintoken',
            name='access_token_jti',
            field=models.CharField(blank=True, default='', max_length=64),
        ),
    ]

