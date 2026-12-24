"""Recria no banco as mídias que já estão no Cloudinary, a partir de um arquivo de registros."""
import json
from datetime import date
from pathlib import Path

from django.db import transaction

from .models import Cidade, Midia, Pais


@transaction.atomic
def importar_registros(arquivo: Path):
    """Recria no banco as mídias já enviadas ao Cloudinary (ex.: as da importação de pastas).

    Não reenvia arquivos. Quem já existe (pelo cloudinary_id) fica como está, para
    não desfazer o que foi editado no painel. Capa só é definida em cidade que não tem.
    """
    criadas = ja = 0
    for r in json.loads(Path(arquivo).read_text(encoding="utf-8")):
        if Midia.objects.filter(cloudinary_id=r["cloudinary_id"]).exists():
            ja += 1
            continue
        pais, _ = Pais.objects.get_or_create(nome=r["pais"])
        cidade, _ = Cidade.objects.get_or_create(nome=r["cidade"], pais=pais)
        midia = Midia.objects.create(
            cloudinary_id=r["cloudinary_id"], cidade=cidade, tipo=r["tipo"], formato=r["formato"],
            resumo=r.get("resumo", ""), ordem=r.get("ordem", 0), titulo=r.get("titulo", ""),
            descricao=r.get("descricao", ""), ativa=r.get("ativa", True), destaque=r.get("destaque", False),
            data_registro=date.fromisoformat(r["data_registro"]) if r.get("data_registro") else None,
        )
        criadas += 1
        if r.get("capa") and not cidade.foto_capa_id:
            cidade.foto_capa = midia
            cidade.save(update_fields=["foto_capa"])
    return criadas, ja
