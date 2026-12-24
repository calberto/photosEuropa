import pytest

from core import acesso
from core.models import Configuracao


@pytest.mark.django_db
def test_sem_senha_galeria_fechada():
    assert acesso.galeria_aberta() is False
    assert acesso.confere_senha_visitante("qualquer") is False


@pytest.mark.django_db
def test_definir_e_conferir():
    acesso.definir_senha_visitante("abc123")
    assert acesso.galeria_aberta() is True
    assert acesso.confere_senha_visitante("abc123") is True
    assert acesso.confere_senha_visitante("errada") is False


@pytest.mark.django_db
def test_espacos_nas_pontas_ignorados():
    acesso.definir_senha_visitante(" abc123 ")
    assert acesso.confere_senha_visitante("  abc123 ") is True
    assert acesso.confere_senha_visitante("abc123") is True


@pytest.mark.django_db
def test_senha_curta_recusada():
    with pytest.raises(ValueError):
        acesso.definir_senha_visitante("abc")


@pytest.mark.django_db
def test_trocar_aumenta_versao():
    antes = acesso.versao_atual()
    acesso.definir_senha_visitante("abc123")
    acesso.definir_senha_visitante("xyz789")
    assert acesso.versao_atual() == antes + 2


@pytest.mark.django_db
def test_hash_nao_e_texto_puro():
    acesso.definir_senha_visitante("abc123")
    guardado = Configuracao.atual().senha_visitante
    assert guardado.startswith("pbkdf2_") and "abc123" not in guardado
