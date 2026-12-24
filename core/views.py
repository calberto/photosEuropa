import unicodedata

from django.db.models import Count, Prefetch, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from . import limite
from .acesso import confere_senha_visitante, galeria_aberta, versao_atual
from .models import Cidade, Local, Midia, Pais, Viagem

TRINTA_DIAS = 30 * 24 * 60 * 60


def entrar(request):
    proximo = request.GET.get("proximo") or request.POST.get("proximo") or "/"
    if not url_has_allowed_host_and_scheme(proximo, allowed_hosts={request.get_host()},
                                           require_https=request.is_secure()):
        proximo = "/"
    contexto = {"proximo": proximo, "aberta": galeria_aberta()}

    if request.method == "POST" and contexto["aberta"]:
        if limite.bloqueado(request, "visitante"):
            contexto["erro"] = limite.AVISO
        elif confere_senha_visitante(request.POST.get("senha", "")):
            limite.limpar(request, "visitante")
            request.session.cycle_key()
            request.session["visitante_versao"] = versao_atual()
            request.session.set_expiry(TRINTA_DIAS)
            return redirect(proximo)
        else:
            limite.registrar_erro(request, "visitante")
            contexto["erro"] = "Hmm, essa senha não confere. Confira com o Carlos e tente de novo."

    return render(request, "core/entrar.html", contexto)


def robots_txt(request):
    return HttpResponse("User-agent: *\nDisallow: /\n", content_type="text/plain")


def _cidades_ativas():
    return (
        Cidade.objects.filter(ativa=True)
        .select_related("foto_capa")
        .annotate(total=Count("midias", filter=Q(midias__ativa=True)))
    )


def inicio(request):
    destaques = list(Midia.objects.filter(ativa=True, destaque=True, tipo="foto", cidade__ativa=True,
                                         cidade__pais__ativa=True)[:8])
    if not destaques:
        destaques = list(
            Midia.objects.filter(ativa=True, tipo="foto", cidade__ativa=True, cidade__pais__ativa=True,
                                 pk__in=Cidade.objects.filter(ativa=True, pais__ativa=True).values("foto_capa"))[:8]
        )
    paises = (
        Pais.objects.filter(ativa=True, cidades__ativa=True)
        .distinct()
        .prefetch_related(Prefetch("cidades", queryset=_cidades_ativas(), to_attr="cidades_ativas"))
    )
    return render(request, "core/inicio.html", {"destaques": destaques, "paises": paises})


def pais(request, slug):
    pais = get_object_or_404(Pais, slug=slug, ativa=True)
    cidades = _cidades_ativas().filter(pais=pais)
    return render(request, "core/pais.html", {"pais": pais, "cidades": cidades})


def cidade(request, slug):
    cidade = get_object_or_404(Cidade.objects.select_related("pais"), slug=slug, ativa=True, pais__ativa=True)
    todas = cidade.midias.filter(ativa=True)
    viagens = Viagem.objects.filter(ativa=True, midias__in=todas).distinct()
    locais = Local.objects.filter(ativa=True, midias__in=todas).distinct()

    midias = todas.select_related("cidade")
    viagem_escolhida = request.GET.get("viagem") or ""
    local_escolhido = request.GET.get("local") or ""
    if viagem_escolhida:
        midias = midias.filter(viagem__slug=viagem_escolhida)
    if local_escolhido.isdigit():
        midias = midias.filter(local_id=int(local_escolhido))
    midias = list(midias)

    dados_midias = [
        {
            "id": m.pk,
            "tipo": m.tipo,
            "mini": m.url_miniatura,
            "grande": m.url_grande,
            "original": m.url_original,
            "titulo": m.titulo_exibicao,
            "descricao": m.descricao,
            "data": m.data_registro.strftime("%d/%m/%Y") if m.data_registro else "",
        }
        for m in midias
    ]
    return render(request, "core/cidade.html", {
        "cidade": cidade,
        "midias": midias,
        "dados_midias": dados_midias,
        "viagens": viagens,
        "locais": locais,
        "viagem_escolhida": viagem_escolhida,
        "local_escolhido": local_escolhido,
        "total_cidade": todas.count(),
    })


def _normalizar(texto):
    """Minúsculas e sem acentos: 'ITÁLIA' e 'italia' viram 'italia'."""
    sem_acento = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in sem_acento if unicodedata.category(c) != "Mn").casefold()


def busca(request):
    termo = (request.GET.get("q") or "").strip()[:100]
    contexto = {"termo": termo, "vazio": not termo, "cidades": [], "midias": []}
    if termo:
        alvo = _normalizar(termo)
        # O acervo é pequeno: comparar em Python permite ignorar acentos em qualquer banco.
        cidades = _cidades_ativas().filter(pais__ativa=True).select_related("pais")
        contexto["cidades"] = [
            c for c in cidades if alvo in _normalizar(c.nome) or alvo in _normalizar(c.pais.nome)
        ][:24]
        midias = Midia.objects.filter(ativa=True, cidade__ativa=True, cidade__pais__ativa=True).select_related(
            "cidade", "local", "viagem"
        )
        contexto["midias"] = [
            m for m in midias
            if any(alvo in _normalizar(t) for t in (
                m.titulo, m.descricao, m.cidade.nome,
                m.local.nome if m.local else "", m.viagem.nome if m.viagem else "",
            ))
        ][:60]
    return render(request, "core/busca.html", contexto)
