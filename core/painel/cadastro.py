"""Peças reaproveitadas pelas telas de cadastro do painel."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render


def salvar(request, form_class, instancia, *, titulo, voltar, aviso, **form_kwargs):
    form = form_class(request.POST or None, instance=instancia, **form_kwargs)
    if request.method == "POST" and form.is_valid():
        objeto = form.save()
        messages.success(request, aviso)
        return objeto, None
    return None, render(request, "core/painel/formulario.html",
                        {"form": form, "titulo": titulo, "voltar": voltar})


def mudar_ativa(request, modelo, pk, ativa, aviso, destino):
    objeto = get_object_or_404(modelo, pk=pk)
    objeto.ativa = ativa
    objeto.save(update_fields=["ativa"])
    messages.success(request, aviso)
    return redirect(destino)
