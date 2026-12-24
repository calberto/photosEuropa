#!/bin/sh
set -e
# Roteiro de partida no servidor (usado pelo render.yaml e pelo Procfile).
python manage.py esperar_banco
python manage.py migrate --noinput
python manage.py carregar_dados_iniciais
python manage.py criar_acessos
exec gunicorn photosEuropa.wsgi --bind "0.0.0.0:${PORT:-8000}" --workers 2 --timeout 60 --access-logfile -
