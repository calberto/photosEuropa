#!/bin/sh
# Envia ao Cloudinary as fotos e vídeos de ~/Imagens/viagemEuropa que ainda faltam,
# grava dados_iniciais/midias_europa.json (o que o servidor carrega na 1ª partida),
# roda os testes e faz o commit. Pode rodar quantas vezes quiser: nada se repete.
set -e
cd "$(dirname "$0")"
PY=${PY:-../Erica/.venv/bin/python}
FOTOS=${FOTOS:-/run/media/carlos/84bbb468-d14d-49f4-b569-63cc8f06f76b/home/carlos/Imagens/viagemEuropa}

# Até 3 rodadas: arquivos que falharam por queda de conexão são tentados de novo.
for rodada in 1 2 3; do
  echo "== Rodada de envio $rodada"
  $PY -u manage.py importar_pasta "$FOTOS" --enviar 2>&1 | tee -a envio.log
  if $PY manage.py importar_pasta "$FOTOS" | grep -q "Total: 0 novas"; then break; fi
done

echo "== Situação final"
$PY manage.py importar_pasta "$FOTOS" | tail -4
$PY manage.py exportar_registros
$PY -m pytest -q -p no:cacheprovider -W ignore | tail -2

git add dados_iniciais/midias_europa.json
git commit -q -m "Registros das fotos e vídeos da viagem já enviados ao Cloudinary" && echo "== Commit feito"
echo "== Para publicar no GitHub: git push origin main"
