from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0009_financialyearsetup"),
    ]

    operations = [
        migrations.AlterField(
            model_name="financialyearsetup",
            name="status",
            field=models.CharField(
                choices=[("OPEN", "Open"), ("CLOSED", "Closed")],
                default="OPEN",
                max_length=10,
            ),
        ),
    ]
