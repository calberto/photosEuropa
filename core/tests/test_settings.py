import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings

BASE = Path(__file__).resolve().parents[2]


def _check(env):
    full = {k: v for k, v in os.environ.items()
            if k not in ("SECRET_KEY", "DEBUG", "CLOUDINARY_URL", "DATABASE_URL")}
    full.update(env, DJANGO_SETTINGS_MODULE="photosEuropa.settings", DOTENV_DISABLE="1")
    return subprocess.run([sys.executable, "manage.py", "check"], cwd=BASE,
                          env=full, capture_output=True, text=True)


def test_idioma_e_fuso():
    assert settings.LANGUAGE_CODE == "pt-br"
    assert settings.TIME_ZONE == "America/Sao_Paulo"
    assert settings.USE_TZ is True


def test_producao_sem_secret_key_recusa_subir():
    r = _check({"DEBUG": "False"})
    assert r.returncode != 0
    assert "SECRET_KEY" in r.stderr


def test_local_sem_cloudinary_usa_disco():
    r = _check({"DEBUG": "True"})
    assert r.returncode == 0, r.stderr


def test_sem_cloudinary_storage_e_disco():
    assert "FileSystemStorage" in settings.STORAGES["default"]["BACKEND"]


def test_nenhum_segredo_fixo_no_settings():
    texto = (BASE / "photosEuropa" / "settings.py").read_text()
    assert "django-insecure" not in texto
    assert "SECRET_KEY = '" not in texto and 'SECRET_KEY = "' not in texto


def test_com_cloudinary_storage_e_cloudinary():
    full = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    full.update(DEBUG="True", DOTENV_DISABLE="1", DJANGO_SETTINGS_MODULE="photosEuropa.settings",
                CLOUDINARY_URL="cloudinary://123:abc@exemplo")
    r = subprocess.run([sys.executable, "-c",
                        "import django; django.setup(); from django.conf import settings; "
                        "print(settings.STORAGES['default']['BACKEND'])"],
                       cwd=BASE, env=full, capture_output=True, text=True)
    assert "MediaCloudinaryStorage" in r.stdout, r.stderr


def test_collectstatic_funciona_com_cloudinary():
    full = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
    full.update(DEBUG="True", DOTENV_DISABLE="1", DJANGO_SETTINGS_MODULE="photosEuropa.settings",
                CLOUDINARY_URL="cloudinary://123:abc@exemplo")
    r = subprocess.run([sys.executable, "manage.py", "collectstatic", "--dry-run", "--noinput"],
                       cwd=BASE, env=full, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_producao_sem_database_url_recusa_subir():
    r = _check({"DEBUG": "False", "SECRET_KEY": "x" * 50})
    assert r.returncode != 0
    assert "DATABASE_URL" in r.stderr


def test_nenhum_segredo_em_arquivos_rastreados():
    import re
    rastreados = subprocess.run(["git", "ls-files"], cwd=BASE, capture_output=True,
                                text=True).stdout.split()
    assert "backup.json" not in rastreados
    url_com_senha = re.compile(r"postgres(ql)?://[^:\s/]+:[^@\s]+@")
    for nome in rastreados:
        if "/tests/" in nome:  # senhas de teste são fictícias
            continue
        if nome.endswith((".py", ".json", ".txt", ".md", ".yaml", ".toml", ".ini")):
            texto = (BASE / nome).read_text(errors="ignore")
            assert not url_com_senha.search(texto), nome
            assert not re.search(r"password\s*=\s*['\"][^'\"]+['\"]", texto, re.I), nome


def _valores_producao(**extra):
    full = {k: v for k, v in os.environ.items()
            if k not in ("SECRET_KEY", "DEBUG", "CLOUDINARY_URL", "DATABASE_URL", "ALLOWED_HOSTS",
                         "CSRF_TRUSTED_ORIGINS", "RAILWAY_PUBLIC_DOMAIN",
                         "RENDER_EXTERNAL_HOSTNAME")}
    full.update(DEBUG="False", SECRET_KEY="x" * 50, DATABASE_URL="postgres://u:p@h:5432/d",
                DOTENV_DISABLE="1", DJANGO_SETTINGS_MODULE="photosEuropa.settings", **extra)
    codigo = ("import django; django.setup(); from django.conf import settings as s; "
              "print(s.ALLOWED_HOSTS, s.CSRF_TRUSTED_ORIGINS, s.SECURE_SSL_REDIRECT, "
              "s.SECURE_HSTS_SECONDS, s.SECURE_HSTS_PRELOAD, s.SESSION_COOKIE_SECURE, sep='|')")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=BASE, env=full, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip().split("|")


def test_producao_no_railway_aceita_o_dominio_e_exige_https():
    hosts, origens, ssl, hsts, preload, cookie = _valores_producao(RAILWAY_PUBLIC_DOMAIN="galeria.up.railway.app")
    assert "galeria.up.railway.app" in hosts
    assert "https://galeria.up.railway.app" in origens
    assert (ssl, hsts, preload, cookie) == ("True", str(30 * 24 * 3600), "False", "True")


def test_producao_no_render_aceita_o_dominio_e_exige_https():
    hosts, origens, ssl, *_ = _valores_producao(RENDER_EXTERNAL_HOSTNAME="photoseuropa.onrender.com")
    assert "photoseuropa.onrender.com" in hosts
    assert "https://photoseuropa.onrender.com" in origens and ssl == "True"


def test_postgres_fora_do_computador_usa_conexao_criptografada():
    full = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "DEBUG")}
    codigo = ("import django; django.setup(); from django.conf import settings as s; "
              "print(s.DATABASES['default'].get('OPTIONS', {}).get('sslmode'))")
    for url, esperado in (("postgresql://u:p@aws-0-sa-east-1.pooler.supabase.com:5432/postgres", "require"),
                          ("postgresql://u:p@localhost:5432/d", "None")):
        env = {**full, "DEBUG": "True", "DATABASE_URL": url, "DOTENV_DISABLE": "1",
               "DJANGO_SETTINGS_MODULE": "photosEuropa.settings"}
        r = subprocess.run([sys.executable, "-c", codigo], cwd=BASE, env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        assert r.stdout.strip() == esperado


def test_producao_sem_dominio_do_railway_nao_inventa_origem():
    hosts, origens, *_ = _valores_producao(ALLOWED_HOSTS="exemplo.com")
    assert hosts == "['exemplo.com']" and origens == "[]"


def _config_cloudinary(**env):
    full = {k: v for k, v in os.environ.items() if not k.startswith("CLOUDINARY") and k != "DATABASE_URL"}
    full.update(DEBUG="True", DOTENV_DISABLE="1", DJANGO_SETTINGS_MODULE="photosEuropa.settings", **env)
    codigo = ("import django; django.setup(); import cloudinary; from django.conf import settings as s; "
              "from core.painel.envio import envio_configurado; c = cloudinary.config(); "
              "print(c.cloud_name, c.api_key, c.api_secret, s.CLOUDINARY_CLOUD_NAME, envio_configurado())")
    r = subprocess.run([sys.executable, "-c", codigo], cwd=BASE, env=full, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.split()


def test_cloudinary_url_colada_com_nome_aspas_e_espacos_e_limpa():
    assert _config_cloudinary(CLOUDINARY_URL=' CLOUDINARY_URL="cloudinary://123:abc@exemplo" \n') == \
        ["exemplo", "123", "abc", "exemplo", "True"]


def test_cloud_name_separado_nao_atrapalha_a_chave():
    assert _config_cloudinary(CLOUDINARY_URL="cloudinary://123:abc@exemplo",
                              CLOUDINARY_CLOUD_NAME="exemplo") == ["exemplo", "123", "abc", "exemplo", "True"]


def test_cloudinary_url_invalida_nao_derruba_o_site():
    nome, chave, segredo, nome_settings, configurado = _config_cloudinary(
        CLOUDINARY_URL="cloudnary://123:abc@exemplo", CLOUDINARY_CLOUD_NAME="exemplo")
    assert (nome_settings, configurado) == ("exemplo", "False")
