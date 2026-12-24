"""Senha de visitante: guardada só como hash; trocar desconecta todos os visitantes."""
from django.contrib.auth.hashers import check_password, make_password

from .models import Configuracao

TAMANHO_MINIMO = 6


def definir_senha_visitante(senha):
    senha = (senha or "").strip()
    if len(senha) < TAMANHO_MINIMO:
        raise ValueError(f"A senha precisa ter pelo menos {TAMANHO_MINIMO} caracteres.")
    config = Configuracao.atual()
    config.senha_visitante = make_password(senha)
    config.versao_senha += 1
    config.save()


def confere_senha_visitante(senha):
    config = Configuracao.atual()
    if not config.senha_visitante:
        return False
    return check_password((senha or "").strip(), config.senha_visitante)


def versao_atual():
    return Configuracao.atual().versao_senha


def galeria_aberta():
    return bool(Configuracao.atual().senha_visitante)
