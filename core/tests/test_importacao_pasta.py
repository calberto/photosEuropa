import hashlib
from datetime import date

import pytest

from core import importacao_pasta as ip
from core.models import Cidade, Midia, Pais

GRANDE = 30 * 1024  # acima do limite de miniatura


def _arquivo(raiz, caminho, conteudo=None, tamanho=GRANDE):
    p = raiz / caminho
    p.parent.mkdir(parents=True, exist_ok=True)
    cabeca = {".mp4": b"\x00\x00\x00\x18ftypmp42", ".jpeg": b"\xff\xd8\xff\xe0", ".jpg": b"\xff\xd8\xff\xe0"}.get(p.suffix, b"")
    p.write_bytes(conteudo if conteudo is not None else cabeca + caminho.encode() * (tamanho // len(caminho) + 1))
    return p


def _md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()


class NuvemFalsa:
    def __init__(self):
        self.enviados = []

    def __call__(self, caminho, **opcoes):
        self.enviados.append((caminho, opcoes))
        tipo = opcoes["resource_type"]
        return {"public_id": opcoes["public_id"], "resource_type": tipo,
                "format": "mp4" if tipo == "video" else "jpg", "etag": hashlib.md5(open(caminho, "rb").read()).hexdigest()}


MAPA = {"_leia": "x", "roma": ["Itália", "Roma"], "Londres": ["Reino Unido", "Londres"]}


def test_data_do_nome_do_whatsapp():
    assert ip.data_do_nome("WhatsApp Image 2025-09-11 at 18.13.01 (1).jpeg") == date(2025, 9, 11)
    assert ip.data_do_nome("WhatsApp Video 2024-09-04 at 06.49.18.mp4") == date(2024, 9, 4)
    assert ip.data_do_nome("WhatsApp Image 2025-02-31 at 1.jpeg") is None
    assert ip.data_do_nome("roma_1.jpeg") is None


def test_destino_usa_pasta_mais_proxima():
    mapa = {"napole": ["Itália", "Nápoles"], "napole/sul": ["Itália", "Pompeia"]}
    assert ip.destino("napole/2025", mapa) == ("Itália", "Nápoles")
    assert ip.destino("napole/sul/x", mapa) == ("Itália", "Pompeia")
    assert ip.destino("outra", mapa) is None


@pytest.mark.django_db
def test_planejar_classifica_cada_arquivo(tmp_path, galeria):
    existente = _arquivo(tmp_path, "roma/ja.jpeg")
    Midia.objects.filter(pk=galeria["duomo"].pk).update(resumo=_md5(existente))
    _arquivo(tmp_path, "roma/nova_2.jpeg")
    _arquivo(tmp_path, "roma/nova_10.jpeg")
    _arquivo(tmp_path, "roma/zcopia.jpeg", conteudo=(tmp_path / "roma/nova_2.jpeg").read_bytes())
    _arquivo(tmp_path, "roma/estilo.css")
    _arquivo(tmp_path, "roma/pagina_files/avatar.jpg", tamanho=4000)
    _arquivo(tmp_path, "roma/pagina_files/clipe.mp4")
    _arquivo(tmp_path, "semmapa/x.jpeg")
    itens = ip.planejar(tmp_path, MAPA)
    por_nome = {i.relativo: i for i in itens}
    assert por_nome["roma/ja.jpeg"].situacao == "ja_existe"
    assert por_nome["roma/zcopia.jpeg"].situacao == "repetido"
    assert por_nome["roma/estilo.css"].situacao == "ignorado"
    assert por_nome["roma/pagina_files/avatar.jpg"].situacao == "ignorado"
    assert por_nome["roma/pagina_files/clipe.mp4"].situacao == "novo"
    assert por_nome["roma/pagina_files/clipe.mp4"].tipo == "video"
    assert por_nome["semmapa/x.jpeg"].situacao == "sem_destino"
    novos = [i.relativo for i in itens if i.situacao == "novo"]
    # ordem natural: nova_2 antes de nova_10
    assert novos.index("roma/nova_2.jpeg") < novos.index("roma/nova_10.jpeg")


@pytest.mark.django_db
def test_arquivo_grande_demais_e_ignorado(tmp_path, monkeypatch):
    monkeypatch.setitem(ip.LIMITE, "foto", GRANDE - 1)
    _arquivo(tmp_path, "roma/enorme.jpeg")
    (item,) = ip.planejar(tmp_path, MAPA)
    assert item.situacao == "ignorado" and "grande" in item.motivo


@pytest.mark.django_db
def test_enviar_registra_cria_cidade_e_capa_e_nao_repete(tmp_path):
    _arquivo(tmp_path, "Londres/WhatsApp Image 2026-11-09 at 07.54.37.jpeg")
    _arquivo(tmp_path, "Londres/WhatsApp Video 2026-11-09 at 15.12.52.mp4")
    nuvem = NuvemFalsa()
    rel = ip.enviar(ip.planejar(tmp_path, MAPA), enviar_arquivo=nuvem)
    assert rel.enviados == 2 and rel.erros == []
    londres = Cidade.objects.get(nome="Londres", pais__nome="Reino Unido")
    foto = londres.midias.get(tipo="foto")
    video = londres.midias.get(tipo="video")
    assert londres.foto_capa == foto
    assert foto.data_registro == date(2026, 11, 9)
    assert foto.cloudinary_id.startswith("europa/") and len(foto.resumo) == 32
    assert foto.titulo == "" and video.formato == "mp4"
    assert nuvem.enviados[1][1]["resource_type"] == "video"
    assert all(o["media_metadata"] for _, o in nuvem.enviados)
    # segunda rodada: nada novo
    rel2 = ip.enviar(ip.planejar(tmp_path, MAPA), enviar_arquivo=nuvem)
    assert rel2.enviados == 0 and len(nuvem.enviados) == 2
    assert Pais.objects.filter(nome="Reino Unido").count() == 1


@pytest.mark.django_db
def test_erro_num_arquivo_nao_para_os_outros(tmp_path):
    _arquivo(tmp_path, "roma/a.jpeg")
    _arquivo(tmp_path, "roma/b.jpeg")
    nuvem = NuvemFalsa()

    def falha_no_primeiro(caminho, **op):
        if caminho.endswith("a.jpeg"):
            raise OSError("sem internet")
        return nuvem(caminho, **op)

    rel = ip.enviar(ip.planejar(tmp_path, MAPA), enviar_arquivo=falha_no_primeiro)
    assert rel.enviados == 1 and len(rel.erros) == 1 and "a.jpeg" in rel.erros[0]
    assert Midia.objects.filter(cidade__nome="Roma").count() == 1


@pytest.mark.django_db
def test_mapa_do_projeto_cobre_as_pastas_esperadas():
    import json
    from django.conf import settings
    mapa = json.loads((settings.BASE_DIR / "dados_iniciais" / "pastas.json").read_text(encoding="utf-8"))
    assert mapa["Fatima"] == ["Portugal", "Fátima"] and mapa["Madrid"] == ["Espanha", "Madri"]
    assert {c for k, (p, c) in ((k, v) for k, v in mapa.items() if not k.startswith("_"))} == {
        "Aveiro", "Braga", "Fátima", "Porto", "Barcelona", "Madri", "Paris"}
    assert ip.destino("Paris/subpasta", mapa) == ("França", "Paris")


@pytest.mark.django_db
def test_video_pede_versoes_prontas_e_foto_nao(tmp_path):
    _arquivo(tmp_path, "roma/a.jpeg")
    _arquivo(tmp_path, "roma/IMG_0001.mov", conteudo=b"\x00\x00\x00\x14ftypqt  " + b"x" * GRANDE)
    nuvem = NuvemFalsa()
    ip.enviar(ip.planejar(tmp_path, MAPA), enviar_arquivo=nuvem)
    opcoes = {o["resource_type"]: o for _, o in nuvem.enviados}
    assert "eager" not in opcoes["image"]
    assert opcoes["video"]["eager_async"] is True
    assert {"quality": "auto", "format": "mp4"} in opcoes["video"]["eager"]
    assert len(opcoes["video"]["eager"]) == 4


def test_versoes_prontas_batem_com_os_enderecos_do_site(settings):
    from cloudinary.utils import cloudinary_url
    from core.midia import url_midia
    settings.CLOUDINARY_CLOUD_NAME = "demo"
    video = Midia(tipo="video", cloudinary_id="europa/v", formato="mov")
    pedidas = set()
    for versao in ip.versoes_prontas_do_video():
        url, _ = cloudinary_url("europa/v", cloud_name="demo", secure=True, resource_type="video", **versao)
        pedidas.add(url)
    for tamanho in ("mini", "postal", "grande", "original"):
        assert url_midia(video, tamanho) in pedidas, tamanho


@pytest.mark.django_db
def test_live_photo_fica_so_a_foto(tmp_path):
    _arquivo(tmp_path, "roma/IMG_0888.JPEG", conteudo=b"\xff\xd8\xff\xe0" + b"x" * GRANDE)
    _arquivo(tmp_path, "roma/IMG_0888.MOV", conteudo=b"\x00\x00\x00\x14ftypqt  " + b"x" * GRANDE)
    _arquivo(tmp_path, "roma/IMG_0900.MOV", conteudo=b"\x00\x00\x00\x14ftypqt  " + b"y" * GRANDE)
    itens = {i.relativo: i for i in ip.planejar(tmp_path, MAPA)}
    assert itens["roma/IMG_0888.JPEG"].situacao == "novo"
    assert itens["roma/IMG_0888.MOV"].situacao == "ignorado" and "Live Photo" in itens["roma/IMG_0888.MOV"].motivo
    assert itens["roma/IMG_0900.MOV"].situacao == "novo"


def test_avif_e_reconhecida_como_foto(tmp_path):
    p = _arquivo(tmp_path, "x.avif", conteudo=b"\x00\x00\x00\x1cftypavif" + b"x" * GRANDE)
    assert ip.conteudo_confere(p, "foto")


@pytest.mark.django_db
def test_comando_sem_enviar_so_simula(tmp_path, monkeypatch):
    import json
    from io import StringIO
    from django.core.management import call_command
    _arquivo(tmp_path, "Londres/a.jpeg")
    mapa = tmp_path / "mapa.json"
    mapa.write_text(json.dumps(MAPA), encoding="utf-8")
    monkeypatch.setattr(ip, "_enviar_ao_cloudinary", lambda *a, **k: pytest.fail("não podia enviar"))
    saida = StringIO()
    call_command("importar_pasta", str(tmp_path), "--mapa", str(mapa), stdout=saida)
    texto = saida.getvalue()
    assert "1 novas" in texto and "Londres (Reino Unido)" in texto and "nada foi enviado" in texto
    assert Midia.objects.count() == 0 and not Cidade.objects.filter(nome="Londres").exists()


@pytest.mark.django_db
def test_pagina_salva_com_nome_de_video_e_ignorada(tmp_path):
    _arquivo(tmp_path, "roma/video_1.mp4", conteudo=b"<!DOCTYPE html>" + b"x" * GRANDE)
    _arquivo(tmp_path, "roma/foto.jpeg", conteudo=b"<html>" + b"x" * GRANDE)
    itens = ip.planejar(tmp_path, MAPA)
    assert [(i.situacao, i.motivo) for i in itens] == [("ignorado", "não é uma foto de verdade"),
                                                        ("ignorado", "não é um vídeo de verdade")]
