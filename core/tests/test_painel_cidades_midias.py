import pytest

from core.models import Cidade, Local, Midia


@pytest.fixture
def fotos(galeria):
    milao = galeria["milao"]
    torre = Midia.objects.create(cidade=milao, tipo="foto", cloudinary_id="p/torre", formato="jpg", titulo="Torre")
    for ordem, m in enumerate(Midia.objects.filter(cidade=milao, ativa=True).order_by("id")):
        m.ordem = ordem
        m.save()
    return {**galeria, "torre": torre}


@pytest.mark.django_db
def test_criar_cidade(keka, galeria):
    keka.post("/painel/cidades/nova/", {"nome": "Veneza", "pais": galeria["italia"].pk})
    assert Cidade.objects.filter(nome="Veneza", pais=galeria["italia"]).exists()


@pytest.mark.django_db
def test_pagina_da_cidade_no_painel(keka, fotos):
    html = keka.get(f"/painel/cidades/{fotos['milao'].pk}/").content.decode()
    assert "Duomo" in html and "capa" in html and "Enviar fotos para esta cidade" in html


@pytest.mark.django_db
def test_definir_capa(keka, fotos):
    keka.post(f"/painel/midias/{fotos['torre'].pk}/capa/")
    fotos["milao"].refresh_from_db()
    assert fotos["milao"].foto_capa == fotos["torre"]


@pytest.mark.django_db
def test_video_nao_vira_capa(keka, fotos):
    r = keka.post(f"/painel/midias/{fotos['passeio'].pk}/capa/", follow=True)
    fotos["milao"].refresh_from_db()
    assert fotos["milao"].foto_capa == fotos["duomo"]
    assert "A capa precisa ser uma foto." in r.content.decode()


@pytest.mark.django_db
def test_arquivar_capa_passa_para_outra_foto(keka, fotos):
    keka.post(f"/painel/midias/{fotos['duomo'].pk}/arquivar/")
    fotos["milao"].refresh_from_db()
    assert fotos["milao"].foto_capa == fotos["torre"]


@pytest.mark.django_db
def test_arquivar_ultima_foto_deixa_sem_capa_e_inicio_abre(keka, fotos, visitante):
    for chave in ("duomo", "torre"):
        keka.post(f"/painel/midias/{fotos[chave].pk}/arquivar/")
    fotos["milao"].refresh_from_db()
    assert fotos["milao"].foto_capa is None
    assert visitante.get("/").status_code == 200


@pytest.mark.django_db
def test_mover_troca_ordem(keka, fotos):
    keka.post(f"/painel/midias/{fotos['torre'].pk}/mover/-1/")
    ordem = list(Midia.objects.filter(cidade=fotos["milao"], ativa=True).values_list("cloudinary_id", flat=True))
    assert ordem == ["p/duomo", "p/torre", "p/passeio"]


@pytest.mark.django_db
def test_mover_primeira_para_tras_nao_faz_nada(keka, fotos):
    antes = list(Midia.objects.filter(cidade=fotos["milao"], ativa=True).values_list("cloudinary_id", flat=True))
    keka.post(f"/painel/midias/{fotos['duomo'].pk}/mover/-1/")
    depois = list(Midia.objects.filter(cidade=fotos["milao"], ativa=True).values_list("cloudinary_id", flat=True))
    assert antes == depois


@pytest.mark.django_db
def test_alternar_destaque(keka, fotos):
    url = f"/painel/midias/{fotos['duomo'].pk}/destaque/"
    keka.post(url)
    assert Midia.objects.get(pk=fotos["duomo"].pk).destaque is True
    keka.post(url)
    assert Midia.objects.get(pk=fotos["duomo"].pk).destaque is False


@pytest.mark.django_db
def test_editar_midia_muda_titulo(keka, fotos):
    m = fotos["duomo"]
    keka.post(f"/painel/midias/{m.pk}/editar/", {"titulo": "Catedral", "descricao": "Lindo", "data_registro": "2024-06-12",
                                                 "cidade": m.cidade_id, "viagem": "", "local": "", "destaque": ""})
    m.refresh_from_db()
    assert (m.titulo, m.descricao, str(m.data_registro)) == ("Catedral", "Lindo", "2024-06-12")


@pytest.mark.django_db
def test_local_de_outra_cidade_recusado(keka, fotos):
    outro = Local.objects.create(nome="Coliseu", cidade=fotos["pompeia"])
    m = fotos["duomo"]
    r = keka.post(f"/painel/midias/{m.pk}/editar/", {"titulo": "", "descricao": "", "data_registro": "",
                                                     "cidade": m.cidade_id, "viagem": "", "local": outro.pk})
    m.refresh_from_db()
    assert m.local is None and r.status_code == 200


@pytest.mark.django_db
def test_criar_local(keka, fotos):
    keka.post(f"/painel/cidades/{fotos['milao'].pk}/locais/novo/", {"nome": "Duomo"})
    assert Local.objects.filter(nome="Duomo", cidade=fotos["milao"]).exists()


@pytest.mark.django_db
def test_arquivar_cidade_some_da_galeria(keka, fotos, visitante):
    keka.post(f"/painel/cidades/{fotos['milao'].pk}/arquivar/")
    assert visitante.get("/cidade/milao/").status_code == 404
    keka.post(f"/painel/cidades/{fotos['milao'].pk}/restaurar/")
    assert visitante.get("/cidade/milao/").status_code == 200


def _editar(keka, midia, **campos):
    dados = {"titulo": midia.titulo, "descricao": midia.descricao, "data_registro": "",
             "cidade": midia.cidade_id, "viagem": midia.viagem_id or "", "local": midia.local_id or ""}
    dados.update(campos)
    return keka.post(f"/painel/midias/{midia.pk}/editar/", dados)


@pytest.mark.django_db
def test_editar_nao_perde_viagem_e_local_arquivados(keka, fotos):
    from core.models import Viagem
    viagem = Viagem.objects.create(nome="Itália 2024", ativa=False)
    local = Local.objects.create(nome="Duomo", cidade=fotos["milao"], ativa=False)
    m = fotos["duomo"]
    Midia.objects.filter(pk=m.pk).update(viagem=viagem, local=local)
    m.refresh_from_db()
    _editar(keka, m, titulo="Catedral")
    m.refresh_from_db()
    assert (m.titulo, m.viagem, m.local) == ("Catedral", viagem, local)


@pytest.mark.django_db
def test_mudar_de_cidade_ajusta_capas_e_ordem(keka, fotos):
    milao, pompeia, duomo = fotos["milao"], fotos["pompeia"], fotos["duomo"]
    _editar(keka, duomo, cidade=pompeia.pk)
    milao.refresh_from_db(); pompeia.refresh_from_db(); duomo.refresh_from_db()
    assert duomo.cidade == pompeia
    assert milao.foto_capa == fotos["torre"]       # Milão escolhe outra capa
    assert pompeia.foto_capa == duomo              # Pompeia não tinha capa
    assert duomo.ordem >= 10


@pytest.mark.django_db
def test_mudar_de_cidade_com_local_antigo_limpa_o_local(keka, fotos):
    local = Local.objects.create(nome="Duomo", cidade=fotos["milao"])
    m = fotos["duomo"]
    Midia.objects.filter(pk=m.pk).update(local=local)
    m.refresh_from_db()
    _editar(keka, m, cidade=fotos["pompeia"].pk)
    m.refresh_from_db()
    assert (m.cidade, m.local) == (fotos["pompeia"], None)


@pytest.mark.django_db
def test_mudar_de_cidade_escolhendo_local_da_nova(keka, fotos):
    coliseu = Local.objects.create(nome="Fórum", cidade=fotos["pompeia"])
    m = fotos["duomo"]
    _editar(keka, m, cidade=fotos["pompeia"].pk, local=coliseu.pk)
    m.refresh_from_db()
    assert (m.cidade, m.local) == (fotos["pompeia"], coliseu)
