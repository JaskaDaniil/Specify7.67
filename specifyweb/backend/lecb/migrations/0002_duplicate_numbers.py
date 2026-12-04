from django.db import migrations

from specifyweb.backend.lecb.setup import apply_field_config


def forwards(apps, schema_editor):
    apply_field_config(apps, only={"collectionobject": ["text5"]})


class Migration(migrations.Migration):

    dependencies = [
        ('lecb', '0001_herbarium_fields'),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop, atomic=True),
    ]
