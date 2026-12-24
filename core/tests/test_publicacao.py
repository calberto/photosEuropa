import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
RENDER = (BASE / "render.yaml").read_text(encoding="utf-8")
INICIAR = (BASE / "iniciar.sh").read_text(encoding="utf-8")


def test_render_e_procfile_usam_o_mesmo_roteiro_de_partida():
    assert "startCommand: sh iniciar.sh" in RENDER
    assert "plan: free" in RENDER
    # Segredos nunca escritos no arquivo: só declarados, preenchidos no painel do Render.
    for nome in ("DATABASE_URL", "CLOUDINARY_URL", "PAINEL_SENHA", "VISITANTE_SENHA"):
        assert f"key: {nome}\n        sync: false" in RENDER
    assert (BASE / "Procfile").read_text(encoding="utf-8").strip() == "web: sh iniciar.sh"


def test_roteiro_espera_banco_migra_carrega_e_liga_nessa_ordem():
    assert INICIAR.startswith("#!/bin/sh\nset -e")
    ordem = ["esperar_banco", "migrate", "carregar_dados_iniciais", "criar_acessos", "exec gunicorn"]
    posicoes = [INICIAR.index(p) for p in ordem]
    assert posicoes == sorted(posicoes)


def test_producao_entrega_estilos_sem_collectstatic():
    full = {k: v for k, v in os.environ.items()
            if k not in ("SECRET_KEY", "DEBUG", "CLOUDINARY_URL", "DATABASE_URL")}
    full.update(DEBUG="False", SECRET_KEY="x" * 50, DATABASE_URL="postgres://u:p@h:5432/d",
                DOTENV_DISABLE="1", DJANGO_SETTINGS_MODULE="photosEuropa.settings")
    codigo = ("import django; django.setup(); from django.conf import settings as s; "
              "from django.templatetags.static import static; "
              "print(s.STORAGES['staticfiles']['BACKEND'], s.WHITENOISE_USE_FINDERS, static('core/galeria.css'))")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=BASE, env=full, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    backend, finders, url = r.stdout.split()
    assert "Manifest" not in backend and finders == "True" and url == "/static/core/galeria.css"
