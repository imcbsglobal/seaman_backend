# Generated migration for auto-code generation in Customer and User models

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("masters", "0016_alter_tax_country"),
    ]

    operations = [
        # No schema changes needed - just adding methods to models
        # The code generation happens at the application level during save()
        migrations.RunPython(
            migrations.RunPython.noop,
            migrations.RunPython.noop,
        ),
    ]
