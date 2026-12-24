import pytest
from django.core.cache import cache

from core import acesso

SENHA_TESTE = "senha-da-keka"


@pytest.fixture(autouse=True)
def limpar_cache(request):
    # O cache fica no banco: só limpa em testes que usam o banco.
    usa_banco = request.node.get_closest_marker("django_db") or "db" in request.fixturenames
    if usa_banco:
        cache.clear()
    yield
    if usa_banco:
        cache.clear()


@pytest.fixture
def visitante(client, db):
    """Cliente que já digitou a senha de visitante."""
    acesso.definir_senha_visitante(SENHA_TESTE)
    sessao = client.session
    sessao["visitante_versao"] = acesso.versao_atual()
    sessao.save()
    return client


@pytest.fixture
def galeria(settings, db):
    """Itália (Milão com foto, vídeo e foto inativa; Pompeia vazia) e Espanha sem cidades."""
    from core.models import Cidade, Midia, Pais

    settings.CLOUDINARY_CLOUD_NAME = "demo"
    italia = Pais.objects.create(nome="Itália")
    milao = Cidade.objects.create(nome="Milão", pais=italia)
    pompeia = Cidade.objects.create(nome="Pompeia", pais=italia)
    duomo = Midia.objects.create(cidade=milao, tipo="foto", cloudinary_id="p/duomo", formato="jpg", titulo="Duomo")
    Midia.objects.create(cidade=milao, tipo="foto", cloudinary_id="p/escondida", formato="jpg", ativa=False)
    passeio = Midia.objects.create(cidade=milao, tipo="video", cloudinary_id="p/passeio", formato="mp4")
    milao.foto_capa = duomo
    milao.save()
    Pais.objects.create(nome="Espanha")
    return {"italia": italia, "milao": milao, "pompeia": pompeia, "duomo": duomo, "passeio": passeio}


@pytest.fixture
def keka(client, db):
    """Cliente logado como administradora."""
    from django.contrib.auth.models import User

    client.force_login(User.objects.create_user("keka", password="painel-teste-123", is_staff=True))
    return client
