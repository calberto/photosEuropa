from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command

from core.acesso import confere_senha_visitante, versao_atual

SENHA_PAINEL = "Viagem-Europa-2026"


def _rodar(monkeypatch, **env):
    for nome in ("PAINEL_SENHA", "VISITANTE_SENHA"):
        monkeypatch.delenv(nome, raising=False)
    for nome, valor in env.items():
        monkeypatch.setenv(nome, valor)
    saida = StringIO()
    call_command("criar_acessos", stdout=saida)
    return saida.getvalue()


@pytest.mark.django_db
def test_sem_variaveis_nao_faz_nada(monkeypatch):
    texto = _rodar(monkeypatch)
    assert not get_user_model().objects.exists() and "nada a fazer" in texto


@pytest.mark.django_db
def test_cria_conta_e_senha_de_visitante_sem_mostrar_senhas(monkeypatch):
    texto = _rodar(monkeypatch, PAINEL_SENHA=SENHA_PAINEL, VISITANTE_SENHA="amigas123")
    keka = get_user_model().objects.get(username="carlos")
    assert keka.is_staff and keka.is_superuser and keka.check_password(SENHA_PAINEL)
    assert confere_senha_visitante("amigas123")
    assert SENHA_PAINEL not in texto and "amigas123" not in texto


@pytest.mark.django_db
def test_rodar_de_novo_com_as_mesmas_senhas_nao_desconecta_visitantes(monkeypatch):
    _rodar(monkeypatch, PAINEL_SENHA=SENHA_PAINEL, VISITANTE_SENHA="amigas123")
    versao = versao_atual()
    _rodar(monkeypatch, PAINEL_SENHA=SENHA_PAINEL, VISITANTE_SENHA="amigas123")
    assert versao_atual() == versao
    assert get_user_model().objects.count() == 1


@pytest.mark.django_db
def test_senha_fraca_nao_impede_o_site_de_ligar(monkeypatch):
    texto = _rodar(monkeypatch, PAINEL_SENHA="123", VISITANTE_SENHA="abc")
    assert not get_user_model().objects.exists()
    assert not confere_senha_visitante("abc")
    assert "não foi criada" in texto and "não foi definida" in texto
