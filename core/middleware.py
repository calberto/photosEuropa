from urllib.parse import quote

from django.shortcuts import redirect

from .acesso import galeria_aberta, versao_atual

# Rotas que abrem sem senha de visitante. O painel tem login próprio.
ROTAS_LIVRES = ("/entrar/", "/painel/", "/static/", "/robots.txt")
# Sem a barra final (ex.: "/painel" digitado no celular), para não cair na senha de visitante.
ROTAS_LIVRES_EXATAS = ("/painel",)


class PortaDeEntradaMiddleware:
    """Só deixa ver a galeria quem digitou a senha de visitante atual ou é administrador."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not self._pode_passar(request):
            resposta = redirect(f"/entrar/?proximo={quote(request.get_full_path())}")
        else:
            resposta = self.get_response(request)
        resposta["X-Robots-Tag"] = "noindex, nofollow"
        return resposta

    def _pode_passar(self, request):
        if request.path.startswith(ROTAS_LIVRES) or request.path in ROTAS_LIVRES_EXATAS:
            return True
        if request.user.is_authenticated and request.user.is_staff:
            return True
        versao = request.session.get("visitante_versao")
        return versao is not None and galeria_aberta() and versao == versao_atual()
