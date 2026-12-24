"""Regras do painel para as fotos e vídeos de uma cidade: capa, ordem e arquivamento."""
from django.db import transaction
from django.db.models import Max

from core.models import Midia


def definir_capa(midia):
    if midia.tipo != "foto" or not midia.ativa:
        raise ValueError("A capa precisa ser uma foto.")
    cidade = midia.cidade
    cidade.foto_capa = midia
    cidade.save(update_fields=["foto_capa"])


@transaction.atomic
def arquivar_midia(midia):
    midia.ativa = False
    midia.destaque = False
    midia.save(update_fields=["ativa", "destaque"])
    cidade = midia.cidade
    if cidade.foto_capa_id == midia.pk:
        cidade.foto_capa = cidade.midias.filter(ativa=True, tipo="foto").exclude(pk=midia.pk).first()
        cidade.save(update_fields=["foto_capa"])


def proxima_ordem(cidade):
    maior = cidade.midias.aggregate(m=Max("ordem"))["m"]
    return 10 if maior is None else maior + 10


@transaction.atomic
def mover(midia, direcao):
    """Troca a posição da mídia com a vizinha (direcao -1 = para trás, 1 = para frente)."""
    fila = list(Midia.objects.select_for_update().filter(cidade=midia.cidade, ativa=True))
    for posicao, item in enumerate(fila):  # renumera de 10 em 10: sem ordens repetidas
        if item.ordem != (posicao + 1) * 10:
            item.ordem = (posicao + 1) * 10
            item.save(update_fields=["ordem"])
    atual = next((i for i, item in enumerate(fila) if item.pk == midia.pk), None)
    alvo = None if atual is None else atual + direcao
    if alvo is None or not 0 <= alvo < len(fila):
        return False
    a, b = fila[atual], fila[alvo]
    a.ordem, b.ordem = b.ordem, a.ordem
    a.save(update_fields=["ordem"])
    b.save(update_fields=["ordem"])
    return True


@transaction.atomic
def mudou_de_cidade(midia, antiga):
    """Depois de a mídia ir para outra cidade: ajusta as capas das duas e a ordem."""
    if antiga.foto_capa_id == midia.pk:
        antiga.foto_capa = antiga.midias.filter(ativa=True, tipo="foto").exclude(pk=midia.pk).first()
        antiga.save(update_fields=["foto_capa"])
    nova = midia.cidade
    midia.ordem = proxima_ordem(nova)
    midia.save(update_fields=["ordem"])
    if midia.tipo == "foto" and midia.ativa and not nova.foto_capa_id:
        nova.foto_capa = midia
        nova.save(update_fields=["foto_capa"])
