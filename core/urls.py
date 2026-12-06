from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("aydinlatma/", views.privacy, name="privacy"),
    path("saglik/", views.health, name="health"),
]
