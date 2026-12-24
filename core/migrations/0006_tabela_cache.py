from django.core.management import call_command
from django.db import migrations


def criar_tabela_cache(apps, schema_editor):
    call_command("createcachetable", database=schema_editor.connection.alias, verbosity=0)


class Migration(migrations.Migration):
    """Cria a tabela do cache no banco (usada pelo limite de tentativas de senha)."""

    dependencies = [("core", "0005_configuracao")]

    operations = [migrations.RunPython(criar_tabela_cache, migrations.RunPython.noop)]
