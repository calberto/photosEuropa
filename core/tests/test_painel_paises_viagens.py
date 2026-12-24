import pytest

from core.models import Pais, Viagem


@pytest.mark.django_db
def test_criar_pais(keka):
    r = keka.post("/painel/paises/novo/", {"nome": "Portugal", "ordem": 0}, follow=True)
    assert Pais.objects.filter(nome="Portugal", slug="portugal").exists()
    assert "País salvo." in r.content.decode()


@pytest.mark.django_db
def test_nome_repetido_mostra_erro(keka):
    Pais.objects.create(nome="Portugal")
    r = keka.post("/painel/paises/novo/", {"nome": "Portugal", "ordem": 0})
    assert r.status_code == 200 and "Já existe" in r.content.decode()
    assert Pais.objects.count() == 1


@pytest.mark.django_db
def test_editar_pais(keka):
    p = Pais.objects.create(nome="Holanda")
    keka.post(f"/painel/paises/{p.pk}/editar/", {"nome": "Países Baixos", "ordem": 2})
    p.refresh_from_db()
    assert (p.nome, p.ordem) == ("Países Baixos", 2)


@pytest.mark.django_db
def test_arquivar_pais_some_da_galeria_e_restaurar_volta(keka, galeria, visitante):
    italia = galeria["italia"]
    keka.post(f"/painel/paises/{italia.pk}/arquivar/")
    italia.refresh_from_db()
    assert italia.ativa is False
    assert "Itália" in keka.get("/painel/paises/").content.decode()  # continua no painel
    keka.post(f"/painel/paises/{italia.pk}/restaurar/")
    italia.refresh_from_db()
    assert italia.ativa is True


@pytest.mark.django_db
def test_arquivar_exige_post(keka):
    p = Pais.objects.create(nome="Portugal")
    assert keka.get(f"/painel/paises/{p.pk}/arquivar/").status_code == 405


@pytest.mark.django_db
def test_viagem_datas_invertidas_mostra_erro(keka):
    r = keka.post("/painel/viagens/nova/", {"nome": "Itália 2024", "data_inicio": "2024-06-20",
                                            "data_fim": "2024-06-10", "descricao": ""})
    assert "A volta não pode ser antes da ida." in r.content.decode()
    assert not Viagem.objects.exists()


@pytest.mark.django_db
def test_criar_viagem(keka):
    keka.post("/painel/viagens/nova/", {"nome": "Itália 2024", "data_inicio": "2024-06-10",
                                        "data_fim": "2024-06-20", "descricao": "Com a turma"})
    v = Viagem.objects.get()
    assert (v.slug, v.descricao) == ("italia-2024", "Com a turma")
    assert "Itália 2024" in keka.get("/painel/viagens/").content.decode()
