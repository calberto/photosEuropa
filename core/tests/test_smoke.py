import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_sem_migracao_pendente():
    call_command("makemigrations", "--check", "--dry-run")  # levanta SystemExit se faltar


@pytest.mark.django_db
def test_pagina_inicial_abre(visitante):
    assert visitante.get("/").status_code == 200
