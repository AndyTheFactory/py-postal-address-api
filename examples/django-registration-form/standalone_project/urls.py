"""Root URL configuration for standalone Django example."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),  # set_language view used by the language switcher
    path("admin/", admin.site.urls),
    path("", include("registration_app.urls")),
]
