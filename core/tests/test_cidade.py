import json
import re

import pytest

from core.models import Cidade, Midia, Pais, Viagem


def _dados(html):
    bloco = re.search(r'<script id="midias" type="application/json">(.*?)</script>', html, re.S)
    return json.loads(bloco.group(1))


@pytest.mark.django_db
def test_cidade_mostra_miniaturas_e_dados_json(visitante, galeria):
    html = visitante.get("/cidade/milao/").content.decode()
    dados = _dados(html)
    assert [d["tipo"] for d in dados] == ["foto", "video"]
    assert dados[1]["original"].endswith(".mp4")
    assert "w_480" in html and 'id="m%d"' % galeria["duomo"].pk in html
    assert "Ver como apresentação" in html


@pytest.mark.django_db
def test_cidade_sem_midias(visitante, galeria):
    html = visitante.get("/cidade/pompeia/").content.decode()
    assert "Ainda não há fotos aqui." in html
    assert "Ver como apresentação" not in html


@pytest.mark.django_db
def test_titulo_com_html_escapado(visitante, galeria):
    Midia.objects.filter(pk=galeria["duomo"].pk).update(titulo='</script><b>"oi"')
    html = visitante.get("/cidade/milao/").content.decode()
    assert "</script><b>" not in html
    assert _dados(html)[0]["titulo"] == '</script><b>"oi"'


@pytest.mark.django_db
def test_filtro_por_viagem(visitante, galeria):
    viagem = Viagem.objects.create(nome="Itália 2024")
    Midia.objects.filter(pk=galeria["duomo"].pk).update(viagem=viagem)
    dados = _dados(visitante.get("/cidade/milao/?viagem=italia-2024").content.decode())
    assert [d["id"] for d in dados] == [galeria["duomo"].pk]


@pytest.mark.django_db
def test_filtros_so_aparecem_quando_existem(visitante, galeria):
    assert 'class="filtros"' not in visitante.get("/cidade/milao/").content.decode()
    viagem = Viagem.objects.create(nome="Itália 2024")
    Midia.objects.filter(pk=galeria["duomo"].pk).update(viagem=viagem)
    html = visitante.get("/cidade/milao/").content.decode()
    assert 'class="filtros"' in html and "Itália 2024" in html


@pytest.mark.django_db
def test_cidade_inativa_404(visitante, galeria):
    Cidade.objects.filter(nome="Milão").update(ativa=False)
    assert visitante.get("/cidade/milao/").status_code == 404


@pytest.mark.django_db
def test_cidade_de_pais_inativo_404(visitante, galeria):
    Pais.objects.filter(nome="Itália").update(ativa=False)
    assert visitante.get("/cidade/milao/").status_code == 404
