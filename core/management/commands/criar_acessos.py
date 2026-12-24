import os

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand

from core.acesso import confere_senha_visitante, definir_senha_visitante

USUARIO = "carlos"


class Command(BaseCommand):
    help = ("Cria a conta do administrador (PAINEL_SENHA) e a senha de visitante (VISITANTE_SENHA) a partir de "
            "variáveis temporárias do servidor. Nunca mostra as senhas e nunca impede o site de ligar.")

    def handle(self, *args, **op):
        painel = os.environ.get("PAINEL_SENHA", "")
        visitante = os.environ.get("VISITANTE_SENHA", "")
        if not painel and not visitante:
            self.stdout.write("Acessos: nada a fazer.")
            return
        if painel:
            self._conta(painel)
        if visitante:
            self._visitante(visitante)
        self.stdout.write("Acessos: lembre de apagar PAINEL_SENHA e VISITANTE_SENHA no Render.")

    def _conta(self, senha):
        User = get_user_model()
        admin = User.objects.filter(username=USUARIO).first()
        if admin and admin.check_password(senha):
            self.stdout.write(f"Conta {USUARIO}: já está com essa senha.")
            return
        try:
            validate_password(senha, user=admin or User(username=USUARIO))
        except ValidationError:
            self.stdout.write(f"Conta {USUARIO} não foi criada/atualizada: senha fraca demais "
                              "(use pelo menos 8 caracteres, misturando letras e números).")
            return
        if admin is None:
            admin = User(username=USUARIO)
        admin.is_staff = admin.is_superuser = admin.is_active = True
        admin.set_password(senha)
        admin.save()
        self.stdout.write(f"Conta {USUARIO}: pronta.")

    def _visitante(self, senha):
        if confere_senha_visitante(senha):
            self.stdout.write("Senha de visitante: já está definida.")
            return
        try:
            definir_senha_visitante(senha)
        except ValueError:
            self.stdout.write("Senha de visitante não foi definida: precisa de pelo menos 6 caracteres.")
            return
        self.stdout.write("Senha de visitante: definida.")
