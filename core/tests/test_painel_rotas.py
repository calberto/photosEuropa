import pytest
from django.contrib.auth.models import User
from django.urls import get_resolver, reverse

LIVRES = {"entrar", "sair"}


def _rotas_do_painel():
    resolver = get_resolver().namespace_dict["painel"][1]
    nomes = [n for n in resolver.reverse_dict.keys() if isinstance(n, str)]
    for nome in sorted(set(nomes) - LIVRES):
        padrao = resolver.reverse_dict.getlist(nome)[0][0][0][1]
        kwargs = {p: ("x" if p == "slug" else 1) for p in padrao}
        yield nome, reverse(f"painel:{nome}", kwargs=kwargs)


def test_ha_rotas_para_conferir():
    assert len(list(_rotas_do_painel())) >= 2


@pytest.mark.django_db
@pytest.mark.parametrize("metodo", ["get", "post"])
def test_todas_as_rotas_do_painel_exigem_staff(client, metodo):
    comum = User.objects.create_user("amiga", password="qualquer-123")
    for quem in (None, comum):
        client.logout()
        if quem:
            client.force_login(quem)
        for nome, url in _rotas_do_painel():
            r = getattr(client, metodo)(url)
            assert r.status_code == 302 and r["Location"].startswith("/painel/entrar/"), (nome, quem, r.status_code)


@pytest.mark.django_db
def test_inicio_do_painel_mostra_atalhos(keka):
    html = keka.get("/painel/").content.decode()
    for texto in ["Enviar fotos", "Cidades", "Países", "Viagens", "Arquivados", "Senha de visitante"]:
        assert texto in html


@pytest.mark.django_db
def test_painel_sem_barra_vai_para_login(client):
    r = client.get("/painel", follow=True)
    assert r.redirect_chain[-1][0].startswith("/painel/entrar/")
    assert not any(url.startswith("/entrar/") for url, _ in r.redirect_chain)


@pytest.mark.django_db
def test_login_leva_ao_inicio_do_painel(client):
    User.objects.create_user("keka", password="painel-teste-123", is_staff=True)
    r = client.post("/painel/entrar/", {"username": "keka", "password": "painel-teste-123"})
    assert r["Location"] == "/painel/"
