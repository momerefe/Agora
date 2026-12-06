from django.urls import path

from . import views

app_name = "board"

urlpatterns = [
    path("duyurular/", views.announcements, name="announcements"),
    path("takvim/", views.calendar_view, name="calendar"),
    path("takvim/etkinlik/<int:pk>/", views.event_detail, name="event"),
]
