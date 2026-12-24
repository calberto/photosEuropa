import json
from pathlib import Path

import pytest
from django.conf import settings
from django.core.management import call_command

from core.models import Cidade, Midia

ARQUIVO = Path(settings.BASE_DIR) / "dados_iniciais" / "midias_europa.json"
pytestmark = pytest.mark.skipif(not ARQUIVO.exists(), reason="registros ainda não exportados")


def _registros():
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))


@pytest.mark.django_db
def test_carrega_tudo_no_banco_vazio():
    registros = _registros()
    call_command("carregar_dados_iniciais")
    assert Midia.objects.count() == len(registros)
    assert Cidade.objects.count() == len({(r["pais"], r["cidade"]) for r in registros})
    assert not Cidade.objects.filter(foto_capa__isnull=True).exists()


@pytest.mark.django_db
def test_nao_mexe_em_banco_que_ja_tem_midias():
    call_command("carregar_dados_iniciais")
    porto = Cidade.objects.get(nome="Porto")
    porto.nome = "Oporto"
    porto.save()
    call_command("carregar_dados_iniciais")
    assert not Cidade.objects.filter(nome="Porto").exists()
    assert Midia.objects.count() == len(_registros())
