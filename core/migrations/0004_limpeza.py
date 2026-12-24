import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """Remove os campos antigos (já convertidos na 0003) e fixa as regras finais."""

    dependencies = [("core", "0003_converte_dados")]

    operations = [
        migrations.AlterUniqueTogether(name="cidade", unique_together=set()),
        migrations.RemoveField("cidade", "estado"),
        migrations.RemoveField("cidade", "pais"),
        migrations.RenameField("cidade", "pais_ref", "pais"),
        migrations.AlterField(
            "cidade", "pais",
            models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="cidades", to="core.pais"),
        ),
        migrations.AlterField("cidade", "nome", models.CharField(max_length=100)),
        migrations.AlterField("cidade", "slug", models.SlugField(unique=True)),
        migrations.AlterUniqueTogether(name="cidade", unique_together={("nome", "pais")}),
        migrations.RemoveField("midia", "arquivo"),
        migrations.AlterField("midia", "cloudinary_id", models.CharField(max_length=255, unique=True)),
        migrations.AlterField("midia", "tipo", models.CharField(choices=[("foto", "Foto"), ("video", "Vídeo")], max_length=5)),
        migrations.AlterField("midia", "formato", models.CharField(max_length=10)),
    ]
