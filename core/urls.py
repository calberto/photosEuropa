from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("entrar/", views.entrar, name="entrar"),
    path("pais/<slug:slug>/", views.pais, name="pais"),
    path("cidade/<slug:slug>/", views.cidade, name="cidade"),
    path("busca/", views.busca, name="busca"),
]
