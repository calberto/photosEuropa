import pytest

from core.models import Cidade, Midia, Pais, Viagem


@pytest.mark.django_db
def test_arquivados_lista_e_restaura(keka, galeria):
    Pais.objects.create(nome="Portugal", ativa=False)
    Viagem.objects.create(nome="Ibéria 2023", ativa=False)
    html = keka.get("/painel/arquivados/").content.decode()
    assert "Portugal" in html and "Ibéria 2023" in html and "p/escondida" in html
    escondida = Midia.objects.get(cloudinary_id="p/escondida")
    keka.post(f"/painel/midias/{escondida.pk}/restaurar/")
    escondida.refresh_from_db()
    assert escondida.ativa is True
    assert "p/escondida" not in keka.get("/painel/arquivados/").content.decode()


@pytest.mark.django_db
def test_arquivados_vazio(keka):
    assert "Nada arquivado" in keka.get("/painel/arquivados/").content.decode()


@pytest.mark.django_db
def test_restaurar_midia_de_cidade_arquivada_avisa(keka, galeria):
    Cidade.objects.filter(pk=galeria["milao"].pk).update(ativa=False)
    escondida = Midia.objects.get(cloudinary_id="p/escondida")
    r = keka.post(f"/painel/midias/{escondida.pk}/restaurar/", follow=True)
    assert "A cidade desta foto também está arquivada" in r.content.decode()


@pytest.mark.django_db
def test_admin_desligado(visitante):
    assert visitante.get("/admin/").status_code == 404


@pytest.mark.django_db
def test_admin_desligado_para_a_keka(keka):
    assert keka.get("/admin/").status_code == 404
