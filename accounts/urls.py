from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("hesabim/", views.profile, name="profile"),
    path("hesabim/sinif-onay/", views.confirm_grade, name="confirm_grade"),
]
