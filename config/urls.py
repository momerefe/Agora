from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Voice of Students · Site yönetimi"
admin.site.site_title = "Voice of Students"
admin.site.index_title = "Yönetim"

urlpatterns = [
    path("yonetim/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("hesap/", include("allauth.urls")),
    path("", include("core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
