import pytest
from django.contrib.auth.models import User
from django.core.cache import caches
from django.conf import settings

from core import acesso

SENHA = "abc123"


@pytest.fixture
def aberta(db):
    acesso.definir_senha_visitante(SENHA)


@pytest.mark.django_db
def test_xff_falsificado_nao_reseta_contador(client, aberta):
    # O cliente inventa o primeiro valor; o proxy do Railway acrescenta o IP real no fim.
    for i in range(5):
        client.post("/entrar/", {"senha": "errada"}, HTTP_X_FORWARDED_FOR=f"10.0.0.{i}, 9.9.9.9")
    r = client.post("/entrar/", {"senha": SENHA}, HTTP_X_FORWARDED_FOR="10.0.0.99, 9.9.9.9")
    assert "Muitas tentativas" in r.content.decode()


@pytest.mark.django_db
def test_limite_global_entre_ips(client, aberta, settings):
    settings.LIMITE_GLOBAL_TENTATIVAS = 8
    for i in range(8):
        client.post("/entrar/", {"senha": "errada"}, HTTP_X_FORWARDED_FOR=f"9.9.9.{i}")
    r = client.post("/entrar/", {"senha": SENHA}, HTTP_X_FORWARDED_FOR="8.8.8.8")
    assert "Muitas tentativas" in r.content.decode()


@pytest.mark.django_db
def test_login_painel_bloqueia_apos_5_erros(client):
    User.objects.create_user("keka", password="painel-teste-123", is_staff=True)
    for _ in range(5):
        client.post("/painel/entrar/", {"username": "keka", "password": "errada"})
    r = client.post("/painel/entrar/", {"username": "keka", "password": "painel-teste-123"})
    assert r.status_code == 200 and "Muitas tentativas" in r.content.decode()


def test_cache_compartilhado_entre_processos():
    assert "DatabaseCache" in settings.CACHES["default"]["BACKEND"]
