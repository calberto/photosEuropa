from django.contrib import messages
from django.db.models import Count, Q
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.views import LoginView
import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core import limite
from core.acesso import definir_senha_visitante, galeria_aberta
from core.models import Cidade, Local, Midia, Pais, Viagem

from . import cadastro, envio, midias as regras
from .forms_cadastro import CidadeForm, LocalForm, MidiaForm, PaisForm, ViagemForm

from .forms import EntrarPainelForm, SenhaVisitanteForm

so_administradora = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="painel:entrar")


class EntrarView(LoginView):
    template_name = "core/painel/entrar.html"
    authentication_form = EntrarPainelForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        if limite.bloqueado(request, "painel"):
            form = self.get_form()
            form.is_valid = lambda: False  # não confere a senha enquanto bloqueado
            return self.render_to_response(self.get_context_data(form=form, erro_limite=limite.AVISO))
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        limite.limpar(self.request, "painel")
        return super().form_valid(form)

    def form_invalid(self, form):
        limite.registrar_erro(self.request, "painel")
        return super().form_invalid(form)


@so_administradora
def senha_visitante(request):
    form = SenhaVisitanteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        definir_senha_visitante(form.cleaned_data["nova"])
        messages.success(request, "Pronto! A nova senha já vale. Quem estava vendo a galeria "
                                  "vai precisar digitá-la de novo.")
        return redirect("painel:senha_visitante")
    return render(request, "core/painel/senha_visitante.html",
                  {"form": form, "aberta": galeria_aberta()})


@so_administradora
def inicio(request):
    return render(request, "core/painel/inicio.html", {
        "total_midias": Midia.objects.filter(ativa=True).count(),
        "total_cidades": Cidade.objects.filter(ativa=True).count(),
        "total_paises": Pais.objects.filter(ativa=True).count(),
    })


# ---------- Países ----------
ARQUIVADO = "{} arquivad{}. Não aparece mais na galeria, mas pode ser restaurad{}."


@so_administradora
def paises(request):
    itens = [{
        "obj": p,
        "info": f"{p.total} cidade{'s' if p.total != 1 else ''}",
        "editar_url": reverse("painel:pais_editar", args=[p.pk]),
        "arquivar_url": reverse("painel:pais_arquivar", args=[p.pk]),
        "restaurar_url": reverse("painel:pais_restaurar", args=[p.pk]),
    } for p in Pais.objects.annotate(total=Count("cidades", filter=Q(cidades__ativa=True)))]
    return render(request, "core/painel/lista.html", {
        "titulo": "Países", "itens": itens, "novo_url": reverse("painel:pais_novo"),
        "novo_texto": "Novo país", "vazio": "Nenhum país cadastrado ainda.",
    })


@so_administradora
def pais_form(request, pk=None):
    instancia = get_object_or_404(Pais, pk=pk) if pk else None
    _, resposta = cadastro.salvar(request, PaisForm, instancia, voltar=reverse("painel:paises"),
                                  titulo="Editar país" if pk else "Novo país", aviso="País salvo.")
    return resposta or redirect("painel:paises")


@so_administradora
@require_POST
def pais_arquivar(request, pk):
    return cadastro.mudar_ativa(request, Pais, pk, False, ARQUIVADO.format("País", "o", "o"), "painel:paises")


@so_administradora
@require_POST
def pais_restaurar(request, pk):
    return cadastro.mudar_ativa(request, Pais, pk, True, "País restaurado.", "painel:paises")


# ---------- Viagens ----------
@so_administradora
def viagens(request):
    itens = []
    for v in Viagem.objects.annotate(total=Count("midias", filter=Q(midias__ativa=True))):
        periodo = ""
        if v.data_inicio:
            periodo = v.data_inicio.strftime("%d/%m/%Y") + (f" a {v.data_fim.strftime('%d/%m/%Y')}" if v.data_fim else "")
        itens.append({
            "obj": v,
            "info": " — ".join(x for x in [periodo, f"{v.total} foto{'s' if v.total != 1 else ''}"] if x),
            "editar_url": reverse("painel:viagem_editar", args=[v.pk]),
            "arquivar_url": reverse("painel:viagem_arquivar", args=[v.pk]),
            "restaurar_url": reverse("painel:viagem_restaurar", args=[v.pk]),
        })
    return render(request, "core/painel/lista.html", {
        "titulo": "Viagens", "itens": itens, "novo_url": reverse("painel:viagem_nova"),
        "novo_texto": "Nova viagem",
        "vazio": "Nenhuma viagem cadastrada. Viagens são opcionais: servem para agrupar fotos (ex.: “Itália 2024”).",
    })


@so_administradora
def viagem_form(request, pk=None):
    instancia = get_object_or_404(Viagem, pk=pk) if pk else None
    _, resposta = cadastro.salvar(request, ViagemForm, instancia, voltar=reverse("painel:viagens"),
                                  titulo="Editar viagem" if pk else "Nova viagem", aviso="Viagem salva.")
    return resposta or redirect("painel:viagens")


@so_administradora
@require_POST
def viagem_arquivar(request, pk):
    return cadastro.mudar_ativa(request, Viagem, pk, False, ARQUIVADO.format("Viagem", "a", "a"), "painel:viagens")


@so_administradora
@require_POST
def viagem_restaurar(request, pk):
    return cadastro.mudar_ativa(request, Viagem, pk, True, "Viagem restaurada.", "painel:viagens")


# ---------- Cidades ----------
@so_administradora
def cidades(request):
    lista = (Cidade.objects.select_related("pais")
             .annotate(total=Count("midias", filter=Q(midias__ativa=True)))
             .order_by("pais__ordem", "pais__nome", "nome"))
    itens = [{
        "obj": c,
        "info": f"{c.pais.nome} — {c.total} foto{'s' if c.total != 1 else ''}"
                + ("" if c.foto_capa_id else " — sem capa"),
        "detalhe_url": reverse("painel:cidade", args=[c.pk]),
        "editar_url": reverse("painel:cidade_editar", args=[c.pk]),
        "arquivar_url": reverse("painel:cidade_arquivar", args=[c.pk]),
        "restaurar_url": reverse("painel:cidade_restaurar", args=[c.pk]),
    } for c in lista]
    return render(request, "core/painel/lista.html", {
        "titulo": "Cidades", "itens": itens, "novo_url": reverse("painel:cidade_nova"),
        "novo_texto": "Nova cidade", "vazio": "Nenhuma cidade cadastrada ainda.",
    })


@so_administradora
def cidade_form(request, pk=None):
    instancia = get_object_or_404(Cidade, pk=pk) if pk else None
    voltar = reverse("painel:cidade", args=[pk]) if pk else reverse("painel:cidades")
    objeto, resposta = cadastro.salvar(request, CidadeForm, instancia, voltar=voltar,
                                       titulo="Editar cidade" if pk else "Nova cidade", aviso="Cidade salva.")
    return resposta or redirect("painel:cidade", objeto.pk)


@so_administradora
@require_POST
def cidade_arquivar(request, pk):
    return cadastro.mudar_ativa(request, Cidade, pk, False, ARQUIVADO.format("Cidade", "a", "a"), "painel:cidades")


@so_administradora
@require_POST
def cidade_restaurar(request, pk):
    return cadastro.mudar_ativa(request, Cidade, pk, True, "Cidade restaurada.", "painel:cidades")


@so_administradora
def cidade(request, pk):
    cidade = get_object_or_404(Cidade.objects.select_related("pais"), pk=pk)
    return render(request, "core/painel/cidade.html", {
        "cidade": cidade,
        "midias": cidade.midias.filter(ativa=True),
        "locais": cidade.locais.all(),
    })


# ---------- Locais ----------
@so_administradora
def local_form(request, cidade_pk=None, pk=None):
    instancia = get_object_or_404(Local, pk=pk) if pk else Local(cidade=get_object_or_404(Cidade, pk=cidade_pk))
    voltar = reverse("painel:cidade", args=[instancia.cidade_id])
    _, resposta = cadastro.salvar(request, LocalForm, instancia, voltar=voltar,
                                  titulo="Editar local" if pk else f"Novo local em {instancia.cidade.nome}",
                                  aviso="Local salvo.")
    return resposta or redirect(voltar)


@so_administradora
@require_POST
def local_arquivar(request, pk):
    local = get_object_or_404(Local, pk=pk)
    return cadastro.mudar_ativa(request, Local, pk, False, ARQUIVADO.format("Local", "o", "o"),
                                reverse("painel:cidade", args=[local.cidade_id]))


# ---------- Mídias ----------
def _volta_cidade(midia):
    return redirect(reverse("painel:cidade", args=[midia.cidade_id]) + f"#p{midia.pk}")


@so_administradora
def midia_editar(request, pk):
    midia = get_object_or_404(Midia, pk=pk)
    _, resposta = cadastro.salvar(request, MidiaForm, midia, voltar=reverse("painel:cidade", args=[midia.cidade_id]),
                                  titulo="Editar foto" if midia.tipo == "foto" else "Editar vídeo",
                                  aviso="Alterações salvas.")
    return resposta or _volta_cidade(midia)


@so_administradora
@require_POST
def midia_capa(request, pk):
    midia = get_object_or_404(Midia, pk=pk)
    try:
        regras.definir_capa(midia)
        messages.success(request, f"Pronto! Essa é a nova capa de {midia.cidade.nome}.")
    except ValueError as erro:
        messages.error(request, str(erro))
    return _volta_cidade(midia)


@so_administradora
@require_POST
def midia_destaque(request, pk):
    midia = get_object_or_404(Midia, pk=pk)
    midia.destaque = not midia.destaque
    midia.save(update_fields=["destaque"])
    messages.success(request, "Vai aparecer na capa da página inicial." if midia.destaque
                     else "Saiu da capa da página inicial.")
    return _volta_cidade(midia)


@so_administradora
@require_POST
def midia_mover(request, pk, direcao):
    midia = get_object_or_404(Midia, pk=pk)
    if direcao in (-1, 1):
        regras.mover(midia, direcao)
    return _volta_cidade(midia)


@so_administradora
@require_POST
def midia_arquivar(request, pk):
    midia = get_object_or_404(Midia, pk=pk)
    regras.arquivar_midia(midia)
    messages.success(request, "Arquivada. Não aparece mais na galeria, mas pode ser restaurada em Arquivados.")
    return redirect("painel:cidade", midia.cidade_id)


@so_administradora
@require_POST
def midia_restaurar(request, pk):
    midia = get_object_or_404(Midia, pk=pk)
    midia.ativa = True
    midia.save(update_fields=["ativa"])
    if not midia.cidade.ativa:
        messages.warning(request, "Restaurada. A cidade desta foto também está arquivada; "
                                  "restaure a cidade para a foto aparecer na galeria.")
        return redirect("painel:arquivados")
    messages.success(request, "Restaurada.")
    return redirect("painel:arquivados") if request.POST.get("voltar") == "arquivados" else _volta_cidade(midia)


# ---------- Envio de fotos e vídeos ----------
@so_administradora
def enviar(request):
    cidade_escolhida = request.GET.get("cidade", "")
    return render(request, "core/painel/enviar.html", {
        "configurado": envio.envio_configurado(),
        "cidades": Cidade.objects.filter(ativa=True).select_related("pais").order_by("pais__nome", "nome"),
        "viagens": Viagem.objects.filter(ativa=True),
        "locais": Local.objects.filter(ativa=True, cidade__ativa=True).order_by("nome"),
        "cidade_escolhida": int(cidade_escolhida) if cidade_escolhida.isdigit() else None,
    })


@so_administradora
@require_POST
def envio_assinatura(request):
    if not envio.envio_configurado():
        return JsonResponse({"erro": "O envio ainda não está configurado."}, status=503)
    return JsonResponse(envio.assinatura_envio())


ERRO_ENVIO = "Não deu para confirmar o envio. Tente de novo."


@so_administradora
@require_POST
def envio_registrar(request):
    try:
        corpo = json.loads(request.body)
        resposta = corpo["resposta"]
        cidade = Cidade.objects.get(pk=int(corpo["cidade"]), ativa=True)
        viagem = Viagem.objects.get(pk=int(corpo["viagem"]), ativa=True) if corpo.get("viagem") else None
        local = Local.objects.get(pk=int(corpo["local"]), ativa=True, cidade=cidade) if corpo.get("local") else None
    except (ValueError, KeyError, TypeError, Cidade.DoesNotExist, Viagem.DoesNotExist, Local.DoesNotExist):
        return JsonResponse({"erro": "Confira a cidade, a viagem e o local escolhidos."}, status=400)
    if not envio.envio_configurado() or not isinstance(resposta, dict) or not envio.resposta_valida(resposta):
        return JsonResponse({"erro": ERRO_ENVIO}, status=400)
    midia = envio.registrar(resposta, cidade, viagem, local)
    return JsonResponse({"id": midia.pk, "mini": midia.url_miniatura}, status=201)


# ---------- Arquivados ----------
@so_administradora
def arquivados(request):
    contexto = {
        "paises": Pais.objects.filter(ativa=False),
        "cidades": Cidade.objects.filter(ativa=False).select_related("pais"),
        "viagens": Viagem.objects.filter(ativa=False),
        "locais": Local.objects.filter(ativa=False).select_related("cidade"),
        "midias": Midia.objects.filter(ativa=False).select_related("cidade"),
    }
    contexto["vazio"] = not any(q.exists() for q in contexto.values())
    return render(request, "core/painel/arquivados.html", contexto)


@so_administradora
@require_POST
def local_restaurar(request, pk):
    return cadastro.mudar_ativa(request, Local, pk, True, "Local restaurado.", "painel:arquivados")
