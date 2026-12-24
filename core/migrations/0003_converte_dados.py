import re

from django.db import migrations
from django.utils.text import slugify

URL_CLOUDINARY = re.compile(r"/(image|video)/upload/(?:v\d+/)?(.+)\.(\w+)$")


def _slug(modelo, texto, pk):
    base = slugify(texto)[:45] or "item"
    slug, n = base, 2
    while modelo.objects.filter(slug=slug).exclude(pk=pk).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


def converter(apps, schema_editor):
    Pais = apps.get_model("core", "Pais")
    Cidade = apps.get_model("core", "Cidade")
    Midia = apps.get_model("core", "Midia")

    for cidade in Cidade.objects.all():
        nome_pais = (cidade.pais or "").strip() or "Sem país"
        pais = Pais.objects.filter(nome__iexact=nome_pais).first()
        if pais is None:
            pais = Pais(nome=nome_pais)
            pais.slug = _slug(Pais, nome_pais, None)
            pais.save()
        cidade.pais_ref = pais
        cidade.slug = _slug(Cidade, cidade.nome, cidade.pk)
        cidade.save()

    for midia in Midia.objects.all():
        caminho = str(midia.arquivo or "")
        achado = URL_CLOUDINARY.search(caminho)
        if achado:
            recurso, public_id, formato = achado.groups()
            midia.tipo = "video" if recurso == "video" else "foto"
            midia.cloudinary_id = public_id
            midia.formato = formato.lower()
        else:
            # Arquivo que nunca chegou ao Cloudinary: fica guardado e inativo (etapa 6).
            formato = caminho.rsplit(".", 1)[-1].lower() if "." in caminho else ""
            midia.tipo = "video" if formato in ("mp4", "webm", "ogg", "mov") else "foto"
            midia.cloudinary_id = f"local/{caminho}"
            midia.formato = formato
            midia.ativa = False
        midia.save()


class Migration(migrations.Migration):
    dependencies = [("core", "0002_estrutura_nova")]

    operations = [migrations.RunPython(converter, migrations.RunPython.noop)]
