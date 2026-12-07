"""Duyurular, takvim ve etkinlik sayfaları."""
from datetime import datetime, time, timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.utils import timezone

from submissions.models import Kind, Status, Submission

from .models import Announcement, Event

User = get_user_model()


def at(days, hour=12, minute=0):
    d = timezone.localdate() + timedelta(days=days)
    return timezone.make_aware(datetime.combine(d, time(hour, minute)))


@pytest.fixture
def student(db):
    return User.objects.create_user("deniz@stu.koc.k12.tr", "Kantin-Sirasi-2026", full_name="Deniz Yılmaz", grade="10")


@pytest.fixture
def signed_in(client, student):
    client.force_login(student)
    return client


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/duyurular/", "/takvim/"])
def test_pages_require_login(client, url):
    assert client.get(url).status_code == 302


# ---------- duyurular ----------

@pytest.mark.django_db
def test_current_announcements_order_and_visibility():
    old = Announcement.objects.create(title="Eski", body="x", publish_at=at(-5))
    new = Announcement.objects.create(title="Yeni", body="x", publish_at=at(-1))
    pinned = Announcement.objects.create(title="Sabit", body="x", publish_at=at(-9), is_pinned=True)
    Announcement.objects.create(title="İleri tarihli", body="x", publish_at=at(2))
    archived = Announcement.objects.create(title="Arşiv", body="x", publish_at=at(-3), is_archived=True)
    assert list(Announcement.objects.current()) == [pinned, new, old]
    assert list(Announcement.objects.archived()) == [archived]


@pytest.mark.django_db
def test_announcements_page_and_archive_tab(signed_in):
    Announcement.objects.create(title="Kantine ikinci kasa", body="Sıralar kısalıyor.", publish_at=at(-1))
    Announcement.objects.create(title="Planlanmış", body="x", publish_at=at(3))
    Announcement.objects.create(title="Fuar teşekkürü", body="x", publish_at=at(-9), is_archived=True)
    html = signed_in.get("/duyurular/").content.decode()
    assert "Kantine ikinci kasa" in html and "Planlanmış" not in html and "Fuar teşekkürü" not in html
    html = signed_in.get("/duyurular/?arsiv=1").content.decode()
    assert "Fuar teşekkürü" in html and "Kantine ikinci kasa" not in html


@pytest.mark.django_db
def test_home_shows_announcements_and_upcoming_events(signed_in):
    Announcement.objects.create(title="Açık oturum duyurusu", body="Gel.", publish_at=at(-1), is_pinned=True)
    Event.objects.create(title="Münazara finali", location="Konferans salonu", starts_at=at(5, 14))
    Event.objects.create(title="Geçmiş fuar", location="Spor salonu", starts_at=at(-5, 12), ends_at=at(-5, 15))
    html = signed_in.get("/").content.decode()
    assert "Açık oturum duyurusu" in html and "Münazara finali" in html
    assert "Geçmiş fuar" not in html
    assert 'href="/takvim/"' in html


# ---------- takvim ----------

@pytest.mark.django_db
def test_calendar_shows_events_on_their_day(signed_in):
    e = Event.objects.create(title="Yılbaşı pazarı", location="Avlu", starts_at=at(0, 12, 30), ends_at=at(0, 16))
    html = signed_in.get("/takvim/").content.decode()
    assert "Yılbaşı pazarı" in html
    assert f'href="/takvim/etkinlik/{e.pk}/"' in html
    assert 'aria-current="date"' in html  # bugün işaretli


@pytest.mark.django_db
def test_calendar_month_navigation(signed_in):
    far = timezone.localdate() + timedelta(days=70)
    Event.objects.create(title="Uzak etkinlik", location="Avlu",
                         starts_at=timezone.make_aware(datetime.combine(far, time(10))))
    assert "Uzak etkinlik" not in signed_in.get("/takvim/").content.decode().split("Yaklaşan etkinlikler")[0]
    html = signed_in.get(f"/takvim/?ay={far:%Y-%m}").content.decode()
    assert "Uzak etkinlik" in html.split("Yaklaşan etkinlikler")[0]


@pytest.mark.django_db
@pytest.mark.parametrize("value", ["2026-13", "abc", "1800-01", ""])
def test_calendar_ignores_bad_month(signed_in, value):
    assert signed_in.get(f"/takvim/?ay={value}").status_code == 200


@pytest.mark.django_db
def test_event_end_must_follow_start():
    e = Event(title="T", location="L", starts_at=at(1, 15), ends_at=at(1, 14))
    with pytest.raises(ValidationError):
        e.full_clean()


@pytest.mark.django_db
def test_upcoming_excludes_finished_events():
    Event.objects.create(title="Bitti", location="L", starts_at=at(-1, 10), ends_at=at(-1, 11))
    running = Event.objects.create(title="Sürüyor", location="L", starts_at=timezone.now() - timedelta(hours=1), ends_at=timezone.now() + timedelta(hours=1))
    soon = Event.objects.create(title="Yakında", location="L", starts_at=at(2))
    assert list(Event.objects.upcoming()) == [running, soon]


# ---------- etkinlik ve öğrenci önerisi ----------

@pytest.mark.django_db
def test_event_from_student_idea(signed_in, student, client):
    idea = Submission.objects.create(author=student, kind=Kind.EVENT, title="Açık hava sineması", body="x", event_audience="tum")
    idea.updates.create(status=Status.NEW)
    event = Event.objects.create(title="Açık hava sineması", location="Avlu", starts_at=at(10, 20), source_submission=idea)
    Announcement.objects.create(title="Sinema gecesi geliyor", body="x", publish_at=at(-1), event=event)

    html = signed_in.get(f"/takvim/etkinlik/{event.pk}/").content.decode()
    assert "Bir öğrenci önerisiyle düzenlendi" in html
    assert "Bu etkinlik senin önerindi!" in html and f'/paylasimlarim/{idea.pk}/' in html
    assert "Sinema gecesi geliyor" in html

    # Öneren öğrencinin paylaşım sayfasında etkinliğe bağlantı
    assert f'/takvim/etkinlik/{event.pk}/' in signed_in.get(f"/paylasimlarim/{idea.pk}/").content.decode()

    # Başka bir öğrenci önerinin kimden geldiğini göremez
    other = User.objects.create_user("ece@stu.koc.k12.tr", "Kantin-Sirasi-2026", full_name="Ece Kaya")
    client.force_login(other)
    html = client.get(f"/takvim/etkinlik/{event.pk}/").content.decode()
    assert "Bir öğrenci önerisiyle düzenlendi" in html
    assert "senin önerindi" not in html and "Deniz" not in html and f'/paylasimlarim/{idea.pk}/' not in html


@pytest.mark.django_db
def test_unknown_event_is_404(signed_in):
    assert signed_in.get("/takvim/etkinlik/999/").status_code == 404


# ---------- menü ve tema ----------

@pytest.mark.django_db
def test_menu_has_calendar_and_theme_toggle(signed_in):
    html = signed_in.get("/").content.decode()
    assert html.count('href="/takvim/"') >= 2  # üst menü ve telefon alt menüsü
    assert "data-theme-toggle" in html
    assert "localStorage.getItem('vos-tema')" in html  # tema sayfa çizilmeden uygulanır


# ---------- örnek içerik komutu ----------

@pytest.mark.django_db
def test_sample_content_command():
    other = Announcement.objects.create(title="Gerçek duyuru", body="x")
    from board.management.commands.ornek_pano import ANNOUNCEMENTS, EVENTS
    call_command("ornek_pano")
    assert Event.objects.count() == len(EVENTS) == 6
    assert Announcement.objects.exclude(pk=other.pk).count() == len(ANNOUNCEMENTS) == 5
    assert not Announcement.objects.filter(title__startswith="[").exists()  # başlıkta işaret yok
    call_command("ornek_pano")  # iki kez çalıştırılınca çoğalmaz
    assert Event.objects.count() == 6
    # Birliğin panelden aynı adla eklediği duyuru örnek sayılmaz, silinmez
    real = Announcement.objects.create(title=ANNOUNCEMENTS[0][0], body="Gerçek", created_by=get_user_model().objects.create_user("can@stu.koc.k12.tr", "Gecerli-Sifre-2026", full_name="Can"))
    call_command("ornek_pano", sil=True)
    assert not Event.objects.exists()
    assert set(Announcement.objects.all()) == {other, real}  # gerçek içeriğe dokunmaz
