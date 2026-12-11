from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    # Главная страница — это список проектов.
    path(
        "",
        RedirectView.as_view(pattern_name="projects:list", permanent=False),
        name="home",
    ),
    # Оба варианта адреса из задания: /projects/list/ и /project/list/.
    path(
        "project/list/",
        RedirectView.as_view(pattern_name="projects:list", permanent=False),
    ),
    path("projects/", include("projects.urls")),
    path("users/", include("users.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
