"""Configure fields and pick lists required by the LECB.

Runs automatically on startup (Specify applies migrations itself).
Only standard Specify columns are used: no table structure is changed.
"""

from django.db import migrations

from specifyweb.backend.lecb.setup import apply_all


class Migration(migrations.Migration):

    dependencies = [
        ('specify', '0048_taxontreedefitem_parent_context_delete'),
    ]

    operations = [
        migrations.RunPython(apply_all, migrations.RunPython.noop, atomic=True),
    ]
