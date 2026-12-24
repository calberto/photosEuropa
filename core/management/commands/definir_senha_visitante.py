from getpass import getpass

from django.core.management.base import BaseCommand, CommandError

from core.acesso import definir_senha_visitante


class Command(BaseCommand):
    help = "Define (ou troca) a senha de visitante da galeria. A senha é digitada no terminal."

    def handle(self, *args, **opcoes):
        senha = getpass("Nova senha de visitante: ")
        if senha != getpass("Repita a senha: "):
            raise CommandError("As duas senhas não são iguais. Nada foi alterado.")
        try:
            definir_senha_visitante(senha)
        except ValueError as erro:
            raise CommandError(str(erro))
        self.stdout.write(self.style.SUCCESS("Senha de visitante definida. Quem estava vendo a galeria vai precisar digitá-la de novo."))
