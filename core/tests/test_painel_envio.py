import json
from datetime import date

import cloudinary
import pytest
from cloudinary.utils import api_sign_request

from core.models import Midia
from core.painel import envio

SEGREDO = "segredo-de-teste"


@pytest.fixture
def nuvem():
    anterior = dict(cloudinary.config().__dict__)
    cloudinary.config(cloud_name="demo", api_key="123456", api_secret=SEGREDO)
    yield
    cloudinary.config().__dict__.clear()
    cloudinary.config().__dict__.update(anterior)


def _resposta(public_id="europa/abc", version=1700000000, tipo="image", formato="jpg", **extra):
    assinatura = api_sign_request({"public_id": public_id, "version": version}, SEGREDO, signature_version=1)
    return {"public_id": public_id, "version": version, "signature": assinatura,
            "resource_type": tipo, "format": formato, **extra}


def _registrar(cliente, cidade, resposta, **extra):
    corpo = {"cidade": cidade.pk, "resposta": resposta, **extra}
    return cliente.post("/painel/envio/registrar/", json.dumps(corpo), content_type="application/json")


@pytest.mark.django_db
def test_assinatura_tem_campos_e_nao_expoe_segredo(keka, nuvem):
    r = keka.post("/painel/envio/assinatura/")
    dados = r.json()
    assert r.status_code == 200
    assert {"cloud_name", "api_key", "timestamp", "public_id", "media_metadata", "signature"} <= set(dados)
    assert dados["public_id"].startswith("europa/") and len(dados["public_id"]) > 20
    assert SEGREDO not in r.content.decode()
    assinados = {k: dados[k] for k in ("timestamp", "public_id", "media_metadata")}
    assert dados["signature"] == api_sign_request(assinados, SEGREDO)


@pytest.mark.django_db
def test_assinatura_exige_post_e_staff(client, keka, nuvem):
    assert keka.get("/painel/envio/assinatura/").status_code == 405
    keka.logout()
    assert client.post("/painel/envio/assinatura/").status_code == 302


@pytest.mark.django_db
def test_registrar_com_assinatura_valida_cria_midia(keka, nuvem, galeria):
    r = _registrar(keka, galeria["milao"], _resposta())
    assert r.status_code == 201
    m = Midia.objects.get(cloudinary_id="europa/abc")
    assert (m.tipo, m.formato, m.cidade, m.ativa) == ("foto", "jpg", galeria["milao"], True)
    assert "mini" in r.json()


@pytest.mark.django_db
def test_registrar_video(keka, nuvem, galeria):
    _registrar(keka, galeria["milao"], _resposta(public_id="europa/v1", tipo="video", formato="mp4"))
    assert Midia.objects.get(cloudinary_id="europa/v1").tipo == "video"


@pytest.mark.django_db
def test_registrar_assinatura_invalida_nao_grava(keka, nuvem, galeria):
    resposta = _resposta()
    resposta["signature"] = "falsa"
    r = _registrar(keka, galeria["milao"], resposta)
    assert r.status_code == 400 and "Não deu para confirmar o envio" in r.json()["erro"]
    assert not Midia.objects.filter(cloudinary_id="europa/abc").exists()


@pytest.mark.django_db
def test_registrar_fora_da_pasta_nao_grava(keka, nuvem, galeria):
    r = _registrar(keka, galeria["milao"], _resposta(public_id="outra/abc"))
    assert r.status_code == 400
    assert not Midia.objects.filter(cloudinary_id="outra/abc").exists()


@pytest.mark.django_db
def test_registrar_duas_vezes_nao_duplica(keka, nuvem, galeria):
    _registrar(keka, galeria["milao"], _resposta())
    _registrar(keka, galeria["milao"], _resposta())
    assert Midia.objects.filter(cloudinary_id="europa/abc").count() == 1


@pytest.mark.django_db
def test_registrar_local_de_outra_cidade_recusado(keka, nuvem, galeria):
    from core.models import Local
    coliseu = Local.objects.create(nome="Coliseu", cidade=galeria["pompeia"])
    r = _registrar(keka, galeria["milao"], _resposta(), local=coliseu.pk)
    assert r.status_code == 400
    assert not Midia.objects.filter(cloudinary_id="europa/abc").exists()


@pytest.mark.django_db
def test_primeira_foto_vira_capa(keka, nuvem, galeria):
    pompeia = galeria["pompeia"]
    _registrar(keka, pompeia, _resposta(public_id="europa/v0", tipo="video", formato="mp4"))
    _registrar(keka, pompeia, _resposta(public_id="europa/f1"))
    _registrar(keka, pompeia, _resposta(public_id="europa/f2"))
    pompeia.refresh_from_db()
    assert pompeia.foto_capa.cloudinary_id == "europa/f1"
    ordem = list(pompeia.midias.values_list("cloudinary_id", flat=True))
    assert ordem == ["europa/v0", "europa/f1", "europa/f2"]


def test_data_da_foto_lida_do_exif():
    assert envio.data_da_foto({"image_metadata": {"DateTimeOriginal": "2022:06:16 12:27:44"}}) == date(2022, 6, 16)
    assert envio.data_da_foto({"image_metadata": {"CreateDate": "2023:01:02 10:00:00"}}) == date(2023, 1, 2)
    assert envio.data_da_foto({"image_metadata": {"DateTimeOriginal": "0000:00:00 00:00:00"}}) is None
    assert envio.data_da_foto({}) is None


@pytest.mark.django_db
def test_sem_configuracao_avisa(keka):
    cloudinary.config().__dict__.pop("api_secret", None)
    html = keka.get("/painel/enviar/").content.decode()
    assert "O envio ainda não está configurado" in html
    assert keka.post("/painel/envio/assinatura/").status_code == 503


@pytest.mark.django_db
def test_tela_de_envio_ja_escolhe_cidade(keka, nuvem, galeria):
    html = keka.get(f"/painel/enviar/?cidade={galeria['milao'].pk}").content.decode()
    assert f'value="{galeria["milao"].pk}" selected' in html


@pytest.mark.django_db
def test_registrar_guarda_resumo_do_etag(keka, nuvem, galeria):
    _registrar(keka, galeria["milao"], _resposta(public_id="europa/e1", etag="0123456789abcdef0123456789abcdef"))
    _registrar(keka, galeria["milao"], _resposta(public_id="europa/e2", etag="não-é-md5"))
    assert Midia.objects.get(cloudinary_id="europa/e1").resumo == "0123456789abcdef0123456789abcdef"
    assert Midia.objects.get(cloudinary_id="europa/e2").resumo == ""
