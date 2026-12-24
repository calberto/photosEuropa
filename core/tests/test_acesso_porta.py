import pytest
from django.contrib.auth.models import User

from core import acesso

SENHA = "abc123"


@pytest.fixture
def aberta(db):
    acesso.definir_senha_visitante(SENHA)


@pytest.mark.django_db
def test_anonimo_vai_para_entrar(client, aberta):
    r = client.get("/")
    assert r.status_code == 302 and r["Location"] == "/entrar/?proximo=/"


@pytest.mark.django_db
def test_senha_certa_libera_e_volta_ao_destino(client, aberta):
    r = client.post("/entrar/?proximo=/", {"senha": SENHA})
    assert r.status_code == 302 and r["Location"] == "/"
    assert client.get("/").status_code == 200


@pytest.mark.django_db
def test_senha_errada_mostra_aviso(client, aberta):
    r = client.post("/entrar/", {"senha": "errada"})
    assert r.status_code == 200
    assert "essa senha não confere" in r.content.decode()
    assert client.get("/").status_code == 302


@pytest.mark.django_db
def test_proximo_externo_ignorado(client, aberta):
    r = client.post("/entrar/?proximo=https://outro-site.com/", {"senha": SENHA})
    assert r["Location"] == "/"


@pytest.mark.django_db
def test_trocar_senha_desconecta_visitante(client, aberta):
    client.post("/entrar/", {"senha": SENHA})
    assert client.get("/").status_code == 200
    acesso.definir_senha_visitante("outra-senha")
    assert client.get("/").status_code == 302


@pytest.mark.django_db
def test_galeria_fechada_avisa(client):
    r = client.get("/entrar/")
    assert r.status_code == 200
    html = r.content.decode()
    assert "ainda não foi aberta" in html and 'name="senha"' not in html
    assert client.post("/entrar/", {"senha": "qualquer"}).status_code == 200
    assert client.get("/").status_code == 302


@pytest.mark.django_db
def test_admin_logado_passa_direto(client):
    keka = User.objects.create_user("keka", password="x-segura-123", is_staff=True)
    client.force_login(keka)
    assert client.get("/").status_code == 200


@pytest.mark.django_db
def test_bloqueio_apos_5_erros(client, aberta):
    for _ in range(5):
        client.post("/entrar/", {"senha": "errada"})
    r = client.post("/entrar/", {"senha": SENHA})
    assert "Muitas tentativas" in r.content.decode()
    assert client.get("/").status_code == 302


@pytest.mark.django_db
def test_robots_txt(client):
    r = client.get("/robots.txt")
    assert r.status_code == 200 and "Disallow: /" in r.content.decode()


@pytest.mark.django_db
def test_cabecalho_noindex_em_toda_resposta(client, aberta):
    for caminho in ["/", "/entrar/", "/robots.txt", "/painel/"]:
        assert client.get(caminho)["X-Robots-Tag"] == "noindex, nofollow"


@pytest.mark.django_db
def test_sessao_dura_30_dias(client, aberta):
    client.post("/entrar/", {"senha": SENHA})
    assert client.session.get_expiry_age() == 30 * 24 * 60 * 60
