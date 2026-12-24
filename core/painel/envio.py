"""Envio de fotos e vídeos direto do navegador para o Cloudinary.

1. O navegador pede uma assinatura (assinatura_envio).
2. Envia o arquivo direto ao Cloudinary, sem passar pelo servidor.
3. Manda a resposta do Cloudinary para registrar(); o servidor confere a
   assinatura dessa resposta antes de gravar qualquer coisa.
A chave secreta nunca sai do servidor.
"""
import re
import time
import uuid
from datetime import date

import cloudinary
from cloudinary.utils import api_sign_request, verify_api_response_signature
from django.db import transaction

from core.models import Midia

from .midias import proxima_ordem

PASTA = "europa"
MD5 = re.compile(r"^[0-9a-f]{32}$")


def envio_configurado():
    cfg = cloudinary.config()
    return bool(cfg.cloud_name and cfg.api_key and cfg.api_secret)


def assinatura_envio():
    cfg = cloudinary.config()
    parametros = {
        "timestamp": int(time.time()),
        "public_id": f"{PASTA}/{uuid.uuid4().hex}",  # nome aleatório, difícil de adivinhar
        "media_metadata": "true",                  # devolve a data em que a foto foi tirada
    }
    return {
        **parametros,
        "signature": api_sign_request(parametros, cfg.api_secret),
        "api_key": cfg.api_key,
        "cloud_name": cfg.cloud_name,
    }


def resposta_valida(dados):
    public_id, versao, assinatura = dados.get("public_id"), dados.get("version"), dados.get("signature")
    if not (isinstance(public_id, str) and public_id.startswith(PASTA + "/") and versao and assinatura):
        return False
    return verify_api_response_signature(public_id, versao, assinatura)


def resumo_do_envio(dados):
    """O etag que o Cloudinary devolve é o MD5 do arquivo enviado."""
    etag = str(dados.get("etag") or "").lower()
    return etag if MD5.match(etag) else ""


def data_da_foto(dados):
    metadados = dados.get("image_metadata") or {}
    for chave in ("DateTimeOriginal", "CreateDate", "DateCreated"):
        texto = str(metadados.get(chave) or "")
        try:
            ano, mes, dia = (int(x) for x in texto[:10].replace("-", ":").split(":"))
            return date(ano, mes, dia)
        except (ValueError, TypeError):
            continue
    return None


@transaction.atomic
def registrar(dados, cidade, viagem=None, local=None):
    """Grava a mídia já conferida. Chamar só depois de resposta_valida(dados)."""
    existente = Midia.objects.filter(cloudinary_id=dados["public_id"]).first()
    if existente:
        return existente
    midia = Midia.objects.create(
        cidade=cidade,
        viagem=viagem,
        local=local,
        tipo="video" if dados.get("resource_type") == "video" else "foto",
        cloudinary_id=dados["public_id"],
        formato=str(dados.get("format") or "")[:10],
        data_registro=data_da_foto(dados),
        resumo=resumo_do_envio(dados),
        ordem=proxima_ordem(cidade),
    )
    if midia.tipo == "foto" and not cidade.foto_capa_id:
        cidade.foto_capa = midia
        cidade.save(update_fields=["foto_capa"])
    return midia
