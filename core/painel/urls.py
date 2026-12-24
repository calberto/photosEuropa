from django.contrib.auth.views import LogoutView
from django.urls import path, register_converter

from . import views


class Direcao:
    """-1 (para trás) ou 1 (para frente)."""

    regex = "-1|1"

    def to_python(self, valor):
        return int(valor)

    def to_url(self, valor):
        return str(valor)


register_converter(Direcao, "direcao")

app_name = "painel"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("entrar/", views.EntrarView.as_view(), name="entrar"),
    path("sair/", LogoutView.as_view(), name="sair"),
    path("senha-visitante/", views.senha_visitante, name="senha_visitante"),
    path("paises/", views.paises, name="paises"),
    path("paises/novo/", views.pais_form, name="pais_novo"),
    path("paises/<int:pk>/editar/", views.pais_form, name="pais_editar"),
    path("paises/<int:pk>/arquivar/", views.pais_arquivar, name="pais_arquivar"),
    path("paises/<int:pk>/restaurar/", views.pais_restaurar, name="pais_restaurar"),
    path("viagens/", views.viagens, name="viagens"),
    path("viagens/nova/", views.viagem_form, name="viagem_nova"),
    path("viagens/<int:pk>/editar/", views.viagem_form, name="viagem_editar"),
    path("viagens/<int:pk>/arquivar/", views.viagem_arquivar, name="viagem_arquivar"),
    path("viagens/<int:pk>/restaurar/", views.viagem_restaurar, name="viagem_restaurar"),
    path("cidades/", views.cidades, name="cidades"),
    path("cidades/nova/", views.cidade_form, name="cidade_nova"),
    path("cidades/<int:pk>/", views.cidade, name="cidade"),
    path("cidades/<int:pk>/editar/", views.cidade_form, name="cidade_editar"),
    path("cidades/<int:pk>/arquivar/", views.cidade_arquivar, name="cidade_arquivar"),
    path("cidades/<int:pk>/restaurar/", views.cidade_restaurar, name="cidade_restaurar"),
    path("cidades/<int:cidade_pk>/locais/novo/", views.local_form, name="local_novo"),
    path("locais/<int:pk>/editar/", views.local_form, name="local_editar"),
    path("locais/<int:pk>/arquivar/", views.local_arquivar, name="local_arquivar"),
    path("midias/<int:pk>/editar/", views.midia_editar, name="midia_editar"),
    path("midias/<int:pk>/capa/", views.midia_capa, name="midia_capa"),
    path("midias/<int:pk>/destaque/", views.midia_destaque, name="midia_destaque"),
    path("midias/<int:pk>/mover/<direcao:direcao>/", views.midia_mover, name="midia_mover"),
    path("midias/<int:pk>/arquivar/", views.midia_arquivar, name="midia_arquivar"),
    path("midias/<int:pk>/restaurar/", views.midia_restaurar, name="midia_restaurar"),
    path("enviar/", views.enviar, name="enviar"),
    path("envio/assinatura/", views.envio_assinatura, name="envio_assinatura"),
    path("envio/registrar/", views.envio_registrar, name="envio_registrar"),
    path("locais/<int:pk>/restaurar/", views.local_restaurar, name="local_restaurar"),
    path("arquivados/", views.arquivados, name="arquivados"),
]
