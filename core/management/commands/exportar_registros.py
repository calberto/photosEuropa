import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from core.models import Midia


class Command(BaseCommand):
    help = ("Grava num arquivo os registros das mídias do banco local (já enviadas ao Cloudinary), "
            "para o servidor recriá-los com importar_registros sem reenviar nenhum arquivo.")

    def add_arguments(self, parser):
        parser.add_argument("--arquivo", default=settings.BASE_DIR / "dados_iniciais" / "midias_europa.json")

    def handle(self, *args, **op):
        registros = []
        for m in Midia.objects.select_related("cidade__pais").order_by("cidade__pais__nome", "cidade__nome", "ordem", "pk"):
            registros.append({
                "cloudinary_id": m.cloudinary_id, "pais": m.cidade.pais.nome, "cidade": m.cidade.nome,
                "tipo": m.tipo, "formato": m.formato, "resumo": m.resumo,
                "data_registro": m.data_registro.isoformat() if m.data_registro else None,
                "ordem": m.ordem, "titulo": m.titulo, "descricao": m.descricao,
                "ativa": m.ativa, "destaque": m.destaque, "capa": m.cidade.foto_capa_id == m.pk,
            })
        Path(op["arquivo"]).write_text(json.dumps(registros, ensure_ascii=False, indent=1), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"{len(registros)} registros gravados em {op['arquivo']}"))
