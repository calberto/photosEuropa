import pytest
from django.db.models import ProtectedError

from core.models import Cidade, Midia, Pais


@pytest.mark.django_db
def test_slug_gerado_e_unico():
    italia = Pais.objects.create(nome="Itália")
    eua = Pais.objects.create(nome="Estados Unidos")
    a = Cidade.objects.create(nome="Roma", pais=italia)
    b = Cidade.objects.create(nome="Roma", pais=eua)
    assert italia.slug == "italia"
    assert a.slug == "roma"
    assert b.slug == "roma-2"


@pytest.mark.django_db
def test_titulo_exibicao_usa_cidade_quando_vazio():
    cidade = Cidade.objects.create(nome="Milão", pais=Pais.objects.create(nome="Itália"))
    m = Midia.objects.create(cidade=cidade, tipo="foto", cloudinary_id="x/1", formato="jpg")
    assert m.titulo_exibicao == "Milão"
    m.titulo = "Duomo"
    assert m.titulo_exibicao == "Duomo"


@pytest.mark.django_db
def test_pais_com_cidade_nao_pode_ser_apagado():
    italia = Pais.objects.create(nome="Itália")
    Cidade.objects.create(nome="Roma", pais=italia)
    with pytest.raises(ProtectedError):
        italia.delete()


def test_midia_tem_resumo_opcional_com_indice():
    from core.models import Midia
    campo = Midia._meta.get_field("resumo")
    assert campo.blank and campo.db_index and campo.max_length == 32
