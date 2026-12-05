from django.db import migrations


def load_catalog(apps, schema_editor):
    from academy.catalog import seed

    seed(apps)


class Migration(migrations.Migration):

    dependencies = [
        ("academy", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(load_catalog, migrations.RunPython.noop),
    ]
