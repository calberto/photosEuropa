import pytest
from django.contrib.staticfiles import finders


@pytest.mark.django_db
def test_entrar_usa_visual_novo(client):
    html = client.get("/entrar/").content.decode()
    assert "galeria.css" in html and "Bodoni+Moda" in html


def test_css_estatico_encontrado():
    assert finders.find("core/galeria.css") is not None
