import pytest
from django.contrib.auth.models import User

from core import acesso

URL = "/painel/senha-visitante/"


@pytest.fixture
def keka(client, db):
    usuario = User.objects.create_user("keka", password="painel-teste-123", is_staff=True)
    client.force_login(usuario)
    return client


@pytest.mark.django_db
def test_tela_senha_exige_login(client):
    r = client.get(URL)
    assert r.status_code == 302 and r["Location"].startswith("/painel/entrar/")


@pytest.mark.django_db
def test_usuario_comum_nao_entra_no_painel(client):
    client.force_login(User.objects.create_user("amiga", password="qualquer-123"))
    r = client.get(URL)
    assert r.status_code == 302 and r["Location"].startswith("/painel/entrar/")


@pytest.mark.django_db
def test_keka_troca_senha(keka, client):
    r = keka.post(URL, {"nova": "praia2026", "confirmacao": "praia2026"}, follow=True)
    assert "A nova senha já vale" in r.content.decode()
    assert acesso.confere_senha_visitante("praia2026")


@pytest.mark.django_db
def test_confirmacao_diferente_mostra_erro(keka):
    r = keka.post(URL, {"nova": "praia2026", "confirmacao": "praia2027"})
    assert "As duas senhas não são iguais" in r.content.decode()
    assert not acesso.galeria_aberta()


@pytest.mark.django_db
def test_senha_curta_mostra_erro(keka):
    r = keka.post(URL, {"nova": "abc", "confirmacao": "abc"})
    assert "pelo menos 6 caracteres" in r.content.decode()


@pytest.mark.django_db
def test_login_errado_mostra_mensagem(client):
    User.objects.create_user("keka", password="painel-teste-123", is_staff=True)
    r = client.post("/painel/entrar/", {"username": "keka", "password": "errada"})
    assert "Usuário ou senha não conferem" in r.content.decode()


@pytest.mark.django_db
def test_login_certo_vai_para_inicio_do_painel(client):
    User.objects.create_user("keka", password="painel-teste-123", is_staff=True)
    r = client.post("/painel/entrar/", {"username": "keka", "password": "painel-teste-123"})
    assert r.status_code == 302 and r["Location"] == "/painel/"

