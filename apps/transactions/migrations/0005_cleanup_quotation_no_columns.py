# Generated migration to clean up old quotation_no columns from database
from django.db import migrations


def cleanup_columns(apps, schema_editor):
    """Drop the old quotation_no columns if they exist"""
    with schema_editor.connection.cursor() as cursor:
        try:
            # Drop the index on quotation_no_id if exists
            cursor.execute("""
                DROP INDEX IF EXISTS transactions_quotation_line_item_quotation_no_id_813768a2_like
            """)
            cursor.execute("""
                DROP INDEX IF EXISTS transactions_quotation_line_item_quotation_no_id_813768a2
            """)
            cursor.execute("""
                DROP INDEX IF EXISTS transaction_quotati_7c9492_idx
            """)
            # Drop the index on quotation_no if exists
            cursor.execute("""
                DROP INDEX IF EXISTS transactions_quotation_line_item_quotation_no_561effcb_like
            """)
            cursor.execute("""
                DROP INDEX IF EXISTS transactions_quotation_line_item_quotation_no_561effcb
            """)
            # Drop the columns
            cursor.execute("""
                ALTER TABLE transactions_quotation_line_item 
                DROP COLUMN IF EXISTS quotation_no_id
            """)
            cursor.execute("""
                ALTER TABLE transactions_quotation_line_item 
                DROP COLUMN IF EXISTS quotation_no
            """)
        except Exception as e:
            print(f"Cleanup warning: {e}")


class Migration(migrations.Migration):

    dependencies = [
        ("transactions", "0004_remove_quotation_quotation_no_and_more"),
    ]

    operations = [
        migrations.RunPython(cleanup_columns, migrations.RunPython.noop),
    ]
