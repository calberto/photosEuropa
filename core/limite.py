"""Limite de tentativas de senha (visitante e painel), compartilhado entre processos.

- Por IP: 5 erros em 15 minutos bloqueiam aquele IP.
- Global: LIMITE_GLOBAL_TENTATIVAS erros em 15 minutos (somando todos os IPs)
  bloqueiam o escopo inteiro, o que não dá para burlar trocando de IP.
"""
from django.conf import settings
from django.core.cache import cache

MAX_POR_IP = 5
JANELA_SEGUNDOS = 15 * 60
AVISO = "Muitas tentativas seguidas. Espere uns 15 minutos e tente outra vez."


def ip_do_cliente(request):
    """IP real: o último valor de X-Forwarded-For, que é o acrescentado pelo proxy
    (o primeiro é o que o próprio cliente inventa); sem proxy, REMOTE_ADDR."""
    encaminhado = [p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
    return encaminhado[-1] if encaminhado else request.META.get("REMOTE_ADDR", "")


def _chaves(request, escopo):
    return f"limite:{escopo}:ip:{ip_do_cliente(request)}", f"limite:{escopo}:global"


def bloqueado(request, escopo):
    por_ip, global_ = _chaves(request, escopo)
    limite_global = getattr(settings, "LIMITE_GLOBAL_TENTATIVAS", 50)
    return cache.get(por_ip, 0) >= MAX_POR_IP or cache.get(global_, 0) >= limite_global


def registrar_erro(request, escopo):
    for chave in _chaves(request, escopo):
        # add só cria se não existir; incr é atômico no cache de banco.
        if not cache.add(chave, 1, JANELA_SEGUNDOS):
            try:
                cache.incr(chave)
            except ValueError:
                cache.set(chave, 1, JANELA_SEGUNDOS)


def limpar(request, escopo):
    cache.delete(_chaves(request, escopo)[0])
