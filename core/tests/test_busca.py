import pytest

from core.models import Cidade, Midia


@pytest.mark.django_db
def test_busca_vazia_convida(visitante, galeria):
    r = visitante.get("/busca/?q=%20%20")
    assert r.context["vazio"] is True
    assert "Duomo" not in r.content.decode()


@pytest.mark.django_db
def test_busca_por_cidade(visitante, galeria):
    r = visitante.get("/busca/?q=milão")
    assert [c.nome for c in r.context["cidades"]] == ["Milão"]


@pytest.mark.django_db
@pytest.mark.parametrize("termo", ["ITÁLIA", "italia", "Itália"])
def test_busca_por_pais_sem_acento_maiuscula(visitante, galeria, termo):
    nomes = {c.nome for c in visitante.get("/busca/", {"q": termo}).context["cidades"]}
    assert nomes == {"Milão", "Pompeia"}


@pytest.mark.django_db
def test_busca_por_titulo_leva_a_foto(visitante, galeria):
    r = visitante.get("/busca/?q=duomo")
    html = r.content.decode()
    assert [m.pk for m in r.context["midias"]] == [galeria["duomo"].pk]
    assert f'href="/cidade/milao/#m{galeria["duomo"].pk}"' in html


@pytest.mark.django_db
def test_busca_nao_mostra_inativos(visitante, galeria):
    Midia.objects.filter(pk=galeria["duomo"].pk).update(ativa=False)
    Cidade.objects.filter(nome="Pompeia").update(ativa=False)
    r = visitante.get("/busca/?q=duomo")
    assert list(r.context["midias"]) == []
    assert "Pompeia" not in {c.nome for c in visitante.get("/busca/?q=italia").context["cidades"]}


@pytest.mark.django_db
def test_busca_sem_resultado(visitante, galeria):
    html = visitante.get("/busca/?q=Lisboa").content.decode()
    assert "Nada encontrado para" in html and "Lisboa" in html
