from django.urls import path

from . import views

app_name = "submissions"

urlpatterns = [
    path("paylas/", views.choose, name="choose"),
    path("paylas/<str:kind>/", views.create, name="create"),
    path("paylasimlarim/", views.my_list, name="list"),
    path("paylasimlarim/<int:pk>/", views.detail, name="detail"),
    path("paylasimlarim/<int:pk>/geri-cek/", views.withdraw, name="withdraw"),
    path("paylasimlarim/<int:pk>/fotograf/", views.photo, name="photo"),
]
