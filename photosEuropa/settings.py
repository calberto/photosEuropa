"""Configurações do projeto.

Tudo que muda entre o computador local e o servidor (Render) vem de variáveis de
ambiente (veja .env.example). Nenhum segredo fica escrito aqui.
"""
import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent

if not os.environ.get("DOTENV_DISABLE"):
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")


def _lista(nome, padrao=""):
    return [item.strip() for item in os.environ.get(nome, padrao).split(",") if item.strip()]


DEBUG = os.environ.get("DEBUG", "False") == "True"

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("Defina a variável de ambiente SECRET_KEY")
    SECRET_KEY = get_random_secret_key()  # só para desenvolvimento local

ALLOWED_HOSTS = _lista("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = _lista("CSRF_TRUSTED_ORIGINS")
# O Render (RENDER_EXTERNAL_HOSTNAME) e o Railway (RAILWAY_PUBLIC_DOMAIN) informam
# sozinhos o endereço público do site.
for _variavel in ("RENDER_EXTERNAL_HOSTNAME", "RAILWAY_PUBLIC_DOMAIN"):
    _dominio = os.environ.get(_variavel, "").strip()
    if _dominio:
        ALLOWED_HOSTS.append(_dominio)
        CSRF_TRUSTED_ORIGINS.append(f"https://{_dominio}")

def _limpar_cloudinary_url(valor):
    """Tolera enganos comuns ao colar a chave no painel: 'CLOUDINARY_URL=' na frente, aspas, espaços."""
    valor = (valor or "").strip().strip("\"'").strip()
    if valor.upper().startswith("CLOUDINARY_URL="):
        valor = valor.split("=", 1)[1].strip().strip("\"'").strip()
    return valor


CLOUDINARY_URL = _limpar_cloudinary_url(os.environ.get("CLOUDINARY_URL")) or None
if CLOUDINARY_URL and not CLOUDINARY_URL.startswith("cloudinary://"):
    # Valor impossível de usar: o site continua no ar, só o envio fica desligado.
    import sys
    print("AVISO: CLOUDINARY_URL não começa com cloudinary:// — envio de fotos desligado.", file=sys.stderr)
    CLOUDINARY_URL = None
    os.environ.pop("CLOUDINARY_URL", None)
if CLOUDINARY_URL:
    # A biblioteca do Cloudinary lê o ambiente ao ser importada: deixa só a URL limpa,
    # porque com CLOUDINARY_CLOUD_NAME presente ela ignoraria a chave da URL.
    os.environ["CLOUDINARY_URL"] = CLOUDINARY_URL
    for _nome in ("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET"):
        os.environ.pop(_nome, None)
# Nome público da conta, usado só para montar endereços de imagem.
CLOUDINARY_CLOUD_NAME = (
    CLOUDINARY_URL.rsplit("@", 1)[-1] if CLOUDINARY_URL and "@" in CLOUDINARY_URL
    else os.environ.get("CLOUDINARY_CLOUD_NAME", "")
)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "crispy_forms",
    "crispy_bootstrap5",
    "core",
]
if CLOUDINARY_URL:
    # Precisa vir antes de django.contrib.staticfiles.
    # Depois de staticfiles: o collectstatic do django-cloudinary-storage 0.3.0
    # não funciona no Django 5 e só precisamos da parte de mídia.
    INSTALLED_APPS += ["cloudinary_storage", "cloudinary"]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "core.middleware.PortaDeEntradaMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "photosEuropa.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "photosEuropa.wsgi.application"

if not DEBUG and not os.environ.get("DATABASE_URL"):
    # Em produção, cair no SQLite apagaria os dados a cada publicação.
    raise ImproperlyConfigured("Defina a variável de ambiente DATABASE_URL")

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
        conn_health_checks=True,
    )
}
_banco = DATABASES["default"]
if _banco["ENGINE"].endswith("postgresql") and _banco.get("HOST") not in ("localhost", "127.0.0.1", ""):
    # Supabase (e qualquer Postgres fora do computador) exige conexão criptografada.
    _banco.setdefault("OPTIONS", {}).setdefault("sslmode", "require")

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

if os.environ.get("TESTES_RAPIDOS"):
    # Só nos testes automáticos: senhas embaralhadas mais rápido.
    PASSWORD_HASHERS = ["core.hashers.PBKDF2RapidoParaTestes"]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
WHITENOISE_USE_FINDERS = True
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES = {
    "default": {
        "BACKEND": (
            "cloudinary_storage.storage.MediaCloudinaryStorage"
            if CLOUDINARY_URL
            else "django.core.files.storage.FileSystemStorage"
        ),
    },
    "staticfiles": {
        # Arquivos servidos direto das pastas do projeto pelo WhiteNoise (sem collectstatic):
        # o Railpack não leva para a imagem final a pasta criada no build.
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

# Cache no banco: compartilhado entre os processos do servidor (limite de tentativas).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "cache_galeria",
    }
}
LIMITE_GLOBAL_TENTATIVAS = 50

LOGIN_URL = "painel:entrar"
LOGIN_REDIRECT_URL = "painel:inicio"
LOGOUT_REDIRECT_URL = "core:inicio"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 30 * 24 * 3600  # 30 dias; sem preload por enquanto
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False

# Erros do servidor vão para o registro (Logs do Render), sem dados pessoais:
# o Django registra a rota e o erro, nunca senhas ou o conteúdo de formulários.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False}},
}
