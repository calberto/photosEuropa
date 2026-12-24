import pytest

from core.models import Midia, Pais


@pytest.mark.django_db
def test_inicio_lista_paises_e_postais(visitante, galeria):
    html = visitante.get("/").content.decode()
    assert "Itália" in html and "Milão" in html and "Pompeia" in html
    assert "w_600" in html and "/cidade/milao/" in html


@pytest.mark.django_db
def test_inicio_usa_destaques_quando_existem(visitante, galeria):
    Midia.objects.filter(cloudinary_id="p/duomo").update(destaque=True)
    contexto = visitante.get("/").context
    assert [m.cloudinary_id for m in contexto["destaques"]] == ["p/duomo"]


@pytest.mark.django_db
def test_inicio_sem_destaque_usa_capas(visitante, galeria):
    contexto = visitante.get("/").context
    assert [m.cloudinary_id for m in contexto["destaques"]] == ["p/duomo"]


@pytest.mark.django_db
def test_pais_sem_cidade_ativa_nao_aparece(visitante, galeria):
    assert "Espanha" not in visitante.get("/").content.decode()


@pytest.mark.django_db
def test_pagina_do_pais(visitante, galeria):
    r = visitante.get("/pais/italia/")
    html = r.content.decode()
    assert r.status_code == 200 and "Milão" in html and "Pompeia" in html


@pytest.mark.django_db
def test_pais_inativo_404(visitante, galeria):
    Pais.objects.filter(nome="Itália").update(ativa=False)
    assert visitante.get("/pais/italia/").status_code == 404


@pytest.mark.django_db
def test_midia_inativa_nao_conta(visitante, galeria):
    html = visitante.get("/").content.decode()
    assert "2 fotos e vídeos" in html  # Milão: foto + vídeo ativos; a inativa não conta


@pytest.mark.django_db
def test_capa_nao_mostra_foto_de_pais_inativo(visitante, galeria):
    Midia.objects.filter(cloudinary_id="p/duomo").update(destaque=True)
    Pais.objects.filter(nome="Itália").update(ativa=False)
    assert visitante.get("/").context["destaques"] == []
    Midia.objects.filter(cloudinary_id="p/duomo").update(destaque=False)
    assert visitante.get("/").context["destaques"] == []
