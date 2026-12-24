import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """Cria País, Viagem e Local e prepara Cidade/Mídia sem apagar nada ainda."""

    dependencies = [("core", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Pais",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nome", models.CharField(max_length=100, unique=True)),
                ("slug", models.SlugField(unique=True)),
                ("ordem", models.PositiveIntegerField(default=0)),
                ("ativa", models.BooleanField(default=True)),
            ],
            options={"verbose_name": "País", "verbose_name_plural": "Países", "ordering": ["ordem", "nome"]},
        ),
        migrations.CreateModel(
            name="Viagem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nome", models.CharField(max_length=150)),
                ("slug", models.SlugField(unique=True)),
                ("data_inicio", models.DateField(blank=True, null=True)),
                ("data_fim", models.DateField(blank=True, null=True)),
                ("descricao", models.TextField(blank=True)),
                ("ativa", models.BooleanField(default=True)),
            ],
            options={"verbose_name_plural": "Viagens", "ordering": ["-data_inicio", "nome"]},
        ),
        migrations.RenameModel("Fotografia", "Midia"),
        migrations.AlterModelOptions(
            name="midia",
            options={"verbose_name": "Mídia", "verbose_name_plural": "Mídias", "ordering": ["ordem", "data_registro", "id"]},
        ),
        migrations.AlterField("midia", "titulo", models.CharField(blank=True, max_length=200)),
        migrations.AlterField("midia", "descricao", models.TextField(blank=True)),
        migrations.AlterField(
            "midia", "cidade",
            models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="midias", to="core.cidade"),
        ),
        migrations.AddField("midia", "data_registro", models.DateField(blank=True, null=True, verbose_name="data em que foi registrada")),
        migrations.AddField(
            "midia", "viagem",
            models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="midias", to="core.viagem"),
        ),
        migrations.AddField("midia", "tipo", models.CharField(choices=[("foto", "Foto"), ("video", "Vídeo")], default="foto", max_length=5)),
        migrations.AddField("midia", "cloudinary_id", models.CharField(max_length=255, null=True)),
        migrations.AddField("midia", "formato", models.CharField(default="", max_length=10)),
        migrations.AddField("midia", "ordem", models.PositiveIntegerField(default=0)),
        migrations.AddField("midia", "destaque", models.BooleanField(default=False)),
        migrations.AddField("cidade", "slug", models.SlugField(blank=True, null=True)),
        migrations.AddField(
            "cidade", "pais_ref",
            models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.pais"),
        ),
        migrations.AddField(
            "cidade", "foto_capa",
            models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to="core.midia"),
        ),
        migrations.CreateModel(
            name="Local",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nome", models.CharField(max_length=150)),
                ("ativa", models.BooleanField(default=True)),
                ("cidade", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="locais", to="core.cidade")),
            ],
            options={"verbose_name_plural": "Locais", "ordering": ["nome"]},
        ),
        migrations.AddField(
            "midia", "local",
            models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="midias", to="core.local"),
        ),
    ]
