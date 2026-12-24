import pytest

from core.midia import url_midia
from core.models import Midia


@pytest.fixture(autouse=True)
def nuvem_demo(settings):
    settings.CLOUDINARY_CLOUD_NAME = "demo"


def _midia(tipo, formato):
    return Midia(tipo=tipo, cloudinary_id="photoskeka/foto_1", formato=formato)


def test_mini_foto():
    url = url_midia(_midia("foto", "jpg"), "mini")
    assert url.startswith("https://res.cloudinary.com/demo/image/upload/")
    assert "w_480" in url and "photoskeka/foto_1" in url


def test_mini_video_e_imagem():
    url = url_midia(_midia("video", "mp4"), "mini")
    assert "/video/upload/" in url and "so_0" in url
    assert url.endswith(".jpg")


def test_original_video_mp4():
    assert url_midia(_midia("video", "mp4"), "original").endswith(".mp4")


def test_propriedades_do_modelo():
    m = _midia("foto", "jpg")
    assert "w_480" in m.url_miniatura and "w_1920" in m.url_grande
    assert m.url_original.endswith("photoskeka/foto_1.jpg")


def test_tamanho_invalido():
    with pytest.raises(ValueError):
        url_midia(_midia("foto", "jpg"), "enorme")


def test_postal_foto():
    url = url_midia(_midia("foto", "jpg"), "postal")
    assert "w_600" in url and "h_750" in url


def test_postal_video_e_imagem():
    url = url_midia(_midia("video", "mp4"), "postal")
    assert "so_0" in url and url.endswith(".jpg") and "g_auto" not in url
