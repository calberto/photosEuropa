from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from core.views import robots_txt

urlpatterns = [
    path("robots.txt", robots_txt),
    path("painel/", include("core.painel.urls")),
    path("", include("core.urls")),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
