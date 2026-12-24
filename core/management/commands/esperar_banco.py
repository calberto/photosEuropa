import time

from django.core.management.base import BaseCommand, CommandError
from django.db import OperationalError, connection

INTERVALO = 2


class Command(BaseCommand):
    help = ("Espera o banco aceitar conexão. No servidor, o banco pode levar alguns "
            "segundos para ficar pronto depois que o serviço liga.")

    def add_arguments(self, parser):
        parser.add_argument("--segundos", type=int, default=60)

    def handle(self, *args, **op):
        tentativas = max(1, op["segundos"] // INTERVALO)
        for n in range(1, tentativas + 1):
            try:
                connection.ensure_connection()
                self.stdout.write(f"Banco pronto (tentativa {n}).")
                return
            except OperationalError:
                connection.close()
                if n < tentativas:
                    time.sleep(INTERVALO)
        raise CommandError(f"O banco não respondeu em {op['segundos']} segundos.")
