import json
from datetime import date

import pytest
from django.core.management import call_command

from core.importacao import importar_registros
from core.models import Cidade, Midia

REG = [
    {"cloudinary_id": "europa/a", "pais": "Reino Unido", "cidade": "Londres", "tipo": "video", "formato": "mp4",
     "resumo": "a" * 32, "data_registro": "2026-11-09", "ordem": 10, "titulo": "", "descricao": "",
     "ativa": True, "destaque": False, "capa": False},
    {"cloudinary_id": "europa/b", "pais": "Reino Unido", "cidade": "Londres", "tipo": "foto", "formato": "jpg",
     "resumo": "b" * 32, "data_registro": None, "ordem": 20, "titulo": "Big Ben", "descricao": "",
     "ativa": True, "destaque": True, "capa": True},
    {"cloudinary_id": "europa/c", "pais": "Itália", "cidade": "Milão", "tipo": "foto", "formato": "jpg",
     "resumo": "c" * 32, "data_registro": None, "ordem": 99, "titulo": "", "descricao": "",
     "ativa": True, "destaque": False, "capa": True},
]


@pytest.fixture
def arquivo(tmp_path):
    p = tmp_path / "reg.json"
    p.write_text(json.dumps(REG), encoding="utf-8")
    return p


@pytest.mark.django_db
def test_importa_cria_cidade_e_respeita_capa_existente(arquivo, galeria):
    criadas, ja = importar_registros(arquivo)
    assert (criadas, ja) == (3, 0)
    londres = Cidade.objects.get(nome="Londres", pais__nome="Reino Unido")
    big_ben = Midia.objects.get(cloudinary_id="europa/b")
    assert londres.foto_capa == big_ben and big_ben.destaque and big_ben.titulo == "Big Ben"
    assert Midia.objects.get(cloudinary_id="europa/a").data_registro == date(2026, 11, 9)
    # Milão já tinha capa (duomo): não é trocada
    assert Cidade.objects.get(nome="Milão").foto_capa == galeria["duomo"]


@pytest.mark.django_db
def test_rodar_de_novo_nao_duplica_nem_desfaz_edicoes(arquivo):
    importar_registros(arquivo)
    Midia.objects.filter(cloudinary_id="europa/b").update(titulo="Editado pela Keka", ativa=False)
    criadas, ja = importar_registros(arquivo)
    assert (criadas, ja) == (0, 3) and Midia.objects.count() == 3
    m = Midia.objects.get(cloudinary_id="europa/b")
    assert (m.titulo, m.ativa) == ("Editado pela Keka", False)
