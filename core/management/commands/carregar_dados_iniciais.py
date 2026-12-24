from django.core.management import call_command
from django.core.management.base import BaseCommand

from core.models import Midia


class Command(BaseCommand):
    help = ("Na primeira publicação (banco sem mídias), carrega as mídias da importação de pastas. "
            "Depois disso não faz nada, para nunca desfazer o que foi mudado no painel.")

    def handle(self, *args, **op):
        if Midia.objects.exists():
            self.stdout.write("Banco já tem mídias: nada a carregar.")
            return
        call_command("importar_registros", stdout=self.stdout)
