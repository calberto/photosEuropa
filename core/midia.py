"""Endereços das fotos e vídeos guardados no Cloudinary.

Só monta endereços públicos (precisa apenas do nome da conta, nunca da chave
secreta). O Cloudinary gera as miniaturas e versões leves na hora.
"""
from cloudinary.utils import cloudinary_url
from django.conf import settings

TRANSFORMACOES = {
    "mini": {"crop": "fill", "gravity": "auto", "width": 480, "height": 480,
             "quality": "auto", "fetch_format": "auto"},
    "postal": {"crop": "fill", "gravity": "auto", "width": 600, "height": 750,
               "quality": "auto", "fetch_format": "auto"},
    "grande": {"crop": "limit", "width": 1920, "height": 1920,
               "quality": "auto", "fetch_format": "auto"},
    "original": {},
}


def url_midia(midia, tamanho):
    """Endereço da mídia no tamanho "mini", "postal", "grande" ou "original"."""
    if tamanho not in TRANSFORMACOES:
        raise ValueError(f"Tamanho desconhecido: {tamanho}")
    opcoes = {"cloud_name": settings.CLOUDINARY_CLOUD_NAME, "secure": True}

    if midia.tipo == "video":
        opcoes["resource_type"] = "video"
        if tamanho == "original":
            opcoes.update(format="mp4", quality="auto")
        else:
            # Para vídeo, miniatura e tamanho grande são o quadro inicial, em imagem.
            transformacao = {k: v for k, v in TRANSFORMACOES[tamanho].items() if k not in ("fetch_format", "gravity")}
            opcoes.update(format="jpg", start_offset=0, **transformacao)
    else:
        opcoes.update(format=midia.formato, **TRANSFORMACOES[tamanho])

    url, _ = cloudinary_url(midia.cloudinary_id, **opcoes)
    return url
