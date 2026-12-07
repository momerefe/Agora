from django.urls import path

from . import views

app_name = "union"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("paylasimlar/", views.inbox, name="inbox"),
    path("paylasim/<int:pk>/", views.detail, name="detail"),
    path("paylasim/<int:pk>/durum/", views.update_status, name="status"),
    path("paylasim/<int:pk>/takvime-ekle/", views.convert_to_event, name="convert"),
    path("paylasim/<int:pk>/rehberlik/", views.refer_to_guidance, name="guidance"),
    path("paylasim/<int:pk>/ustlen/", views.claim, name="claim"),
    path("paylasim/<int:pk>/ic-not/", views.internal_note, name="note"),
    # Aşama 6: moderasyon
    path("paylasim/<int:pk>/gizle/", views.hide, name="hide"),
    path("paylasim/<int:pk>/gizlemeyi-kaldir/", views.unhide, name="unhide"),
    path("paylasim/<int:pk>/kisitla/", views.restrict, name="restrict"),
    path("kisitlamalar/", views.restrictions, name="restrictions"),
    path("kisitlamalar/<int:rpk>/kaldir/", views.unrestrict, name="unrestrict"),
    path("ekip/", views.team, name="team"),
    path("islem-kaydi/", views.audit, name="audit"),
    # Aşama 5: yalnızca Birlik yöneticisi
    path("duyurular/", views.announcements, name="announcements"),
    path("duyurular/yeni/", views.announcement_edit, name="announcement_new"),
    path("duyurular/<int:pk>/", views.announcement_edit, name="announcement_edit"),
    path("duyurular/ogrenci-ara/", views.student_search, name="student_search"),
    path("duyurular/<int:pk>/<str:action>/", views.announcement_action, name="announcement_action"),
    path("etkinlikler/", views.events, name="events"),
    path("etkinlikler/yeni/", views.event_edit, name="event_new"),
    path("etkinlikler/<int:pk>/", views.event_edit, name="event_edit"),
    path("etkinlikler/<int:pk>/sil/", views.event_delete, name="event_delete"),
    path("etkinlikler/<int:pk>/ertele/", views.event_postpone, name="event_postpone"),
]
