# Fix User table - drop and recreate with correct nullable fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("masters", "0008_user"),
    ]

    operations = [
        # Drop the existing table if it was created with wrong schema
        migrations.RunSQL(
            sql="DROP TABLE IF EXISTS masters_user CASCADE;",
            reverse_sql="SELECT 1;"
        ),
        # Recreate the table with correct schema
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("client_id", models.CharField(db_index=True, max_length=50)),
                ("code", models.CharField(max_length=20)),
                ("fy_code", models.CharField(blank=True, default="", max_length=30)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("name", models.CharField(max_length=150)),
                ("username", models.CharField(default="", max_length=100)),
                ("email", models.EmailField(blank=True, max_length=254)),
                ("password", models.CharField(blank=True, max_length=255)),
                ("phone", models.CharField(blank=True, max_length=30)),
                ("role", models.CharField(blank=True, max_length=50)),
                ("department", models.CharField(blank=True, max_length=100)),
                ("is_active", models.BooleanField(default=True)),
                ("central_id", models.IntegerField(blank=True, null=True)),
                ("synced_to_central", models.BooleanField(default=False)),
            ],
            options={
                "ordering": ["code"],
            },
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                fields=["client_id", "code", "fy_code"], name="masters_user_client_code_fy_uniq"
            ),
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                fields=["client_id", "username"], name="masters_user_client_username_uniq"
            ),
        ),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(
                fields=["client_id", "email"], name="masters_user_client_email_uniq"
            ),
        ),
    ]
