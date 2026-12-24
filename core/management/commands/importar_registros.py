from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from core.importacao import importar_registros


class Command(BaseCommand):
    help = "Recria as mídias já enviadas ao Cloudinary a partir de um arquivo de registros. Pode rodar várias vezes."

    def add_arguments(self, parser):
        parser.add_argument("--arquivo", default=settings.BASE_DIR / "dados_iniciais" / "midias_europa.json")

    def handle(self, *args, **op):
        criadas, ja = importar_registros(Path(op["arquivo"]))
        self.stdout.write(self.style.SUCCESS(f"{criadas} criadas, {ja} já existiam"))
