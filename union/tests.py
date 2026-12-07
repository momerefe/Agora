"""Birlik paneli: erişim, gizlilik, durum güncelleme, e-posta, takvime ekleme, rehberlik, işlem kaydı."""
import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail

from board.models import Event
from submissions.models import Kind, Status, Submission

from .models import AuditEntry

User = get_user_model()
PW = "Kantin-Sirasi-2026"


def user(email, name, group=None, grade="11"):
    u = User.objects.create_user(email, PW, full_name=name, grade=grade)
    if group:
        u.groups.add(Group.objects.get(name=group))
    return u


@pytest.fixture
def student(db):
    return user("deniz@stu.koc.k12.tr", "Deniz Yılmaz", grade="10")


@pytest.fixture
def member(db):
    return user("ece@stu.koc.k12.tr", "Ece Kaya", "Birlik üyesi")


@pytest.fixture
def chair(db):
    return user("can@stu.koc.k12.tr", "Can Bulut", "Birlik yöneticisi", grade="12")


def make(author, **kw):
    data = {"kind": Kind.OTHER, "title": "Kütüphane geç kapansın", "body": "19.00'a kadar."}
    data.update(kw)
    s = Submission.objects.create(author=author, **data)
    s.updates.create(status=Status.NEW)
    return s


# ---------- erişim ----------

@pytest.mark.django_db
def test_panel_hidden_from_students(client, student):
    s = make(student)
    assert client.get("/birlik/").status_code == 302  # giriş yok
    client.force_login(student)
    for url in ["/birlik/", f"/birlik/paylasim/{s.pk}/"]:
        assert client.get(url).status_code == 404
    assert client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "x"}).status_code == 404
    assert "Birlik paneli" not in client.get("/").content.decode()


@pytest.mark.django_db
def test_members_see_panel_link_and_badge(client, member, student):
    make(student)
    make(student, title="İkinci")
    client.force_login(member)
    html = client.get("/").content.decode()
    assert 'href="/birlik/"' in html and "Birlik paneli" in html
    assert '<span class="badge"' in html and ">2</span>" in html


# ---------- gelen kutusu ----------

@pytest.mark.django_db
def test_inbox_lists_open_and_hides_anonymous_sender(client, member, student):
    make(student, title="Adıyla gönderilen")
    make(student, title="Gizli gönderilen", is_anonymous=True)
    done = make(student, title="Biten iş")
    done.record(Status.DONE, "Oldu")
    client.force_login(member)
    html = client.get("/birlik/paylasimlar/").content.decode()
    assert "Adıyla gönderilen" in html and "Gizli gönderilen" in html
    assert "Biten iş" not in html  # varsayılan: açık olanlar
    assert html.count("Deniz Yılmaz") == 1  # yalnızca adıyla gönderilende
    assert "Gizli gönderen" in html
    assert "Biten iş" in client.get("/birlik/paylasimlar/?durum=hepsi").content.decode()


@pytest.mark.django_db
def test_inbox_filters(client, member, student):
    make(student, title="Kitap kafe", kind=Kind.SPONSOR, sponsor_business="X", sponsor_reason="Y")
    make(student, title="Satranç turnuvası", kind=Kind.EVENT, event_audience="tum")
    client.force_login(member)
    html = client.get("/birlik/paylasimlar/?tur=sponsorluk").content.decode()
    assert "Kitap kafe" in html and "Satranç" not in html
    html = client.get("/birlik/paylasimlar/?q=satranç").content.decode()
    assert "Satranç turnuvası" in html and "Kitap kafe" not in html


@pytest.mark.django_db
def test_anonymous_sender_hidden_on_detail(client, member, student):
    s = make(student, is_anonymous=True, kind=Kind.SPONSOR, sponsor_business="Kafe", sponsor_reason="Uygun", sponsor_contact="0555 000 00 00")
    client.force_login(member)
    html = client.get(f"/birlik/paylasim/{s.pk}/").content.decode()
    assert "Gizli gönderen" in html
    assert "Deniz" not in html and "deniz@stu.koc.k12.tr" not in html
    assert "0555 000 00 00" in html  # iletişim bilgisi Birliğe görünür


# ---------- durum güncelleme ----------

@pytest.mark.django_db
def test_status_update_notifies_student_in_turkish(client, member, student):
    s = make(student)
    client.force_login(member)
    client.post("/i18n/setlang/", {"language": "en", "next": "/"})  # üye İngilizce kullansa bile
    response = client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "Kütüphane sorumlusuyla görüşüyoruz."})
    assert response.status_code == 302
    s.refresh_from_db()
    assert s.status == Status.IN_REVIEW
    update = s.updates.last()
    assert update.actor == member and update.note == "Kütüphane sorumlusuyla görüşüyoruz."

    assert len(mail.outbox) == 1
    email = mail.outbox[0]
    assert email.to == ["deniz@stu.koc.k12.tr"]
    assert email.subject == "[Voice of Students] Paylaşımının durumu: İnceleniyor · Kütüphane geç kapansın"
    assert "Kütüphane sorumlusuyla görüşüyoruz." in email.body
    assert f"/paylasimlarim/{s.pk}/" in email.body
    assert "Ece" not in email.body  # üyenin adı öğrenciye gitmez

    entry = AuditEntry.objects.get()
    assert entry.actor == member and entry.action == AuditEntry.Action.STATUS and entry.submission == s


@pytest.mark.django_db
def test_student_sees_union_not_member_name(client, member, student):
    s = make(student)
    s.record(Status.IN_REVIEW, "Bakıyoruz.", actor=member)
    client.force_login(student)
    html = client.get(f"/paylasimlarim/{s.pk}/").content.decode()
    assert "Bakıyoruz." in html and "Öğrenci Birliği" in html
    assert "Ece" not in html
    # Panelde ise kimin yazdığı görünür
    client.force_login(member)
    assert "Ece Kaya" in client.get(f"/birlik/paylasim/{s.pk}/").content.decode()


@pytest.mark.django_db
def test_note_is_required_and_reject_needs_reason(client, member, student):
    s = make(student)
    client.force_login(member)
    response = client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "reddedildi", "note": ""})
    assert response.status_code == 400
    s.refresh_from_db()
    assert s.status == Status.NEW and not mail.outbox


@pytest.mark.django_db
def test_add_note_without_changing_status(client, member, student):
    s = make(student)
    s.record(Status.FORWARDED, "Okul yönetimine ilettik.", actor=member)
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "ayni", "note": "Yönetimden henüz yanıt gelmedi."})
    s.refresh_from_db()
    assert s.status == Status.FORWARDED
    assert s.updates.last().note == "Yönetimden henüz yanıt gelmedi."
    assert mail.outbox[0].subject.startswith("[Voice of Students] Paylaşımına yeni bir not")
    assert AuditEntry.objects.get().action == AuditEntry.Action.NOTE


@pytest.mark.django_db
@pytest.mark.parametrize("bad", ["yeni", "geri_cekildi", "uydurma"])
def test_union_cannot_set_system_statuses(client, member, student, bad):
    s = make(student)
    client.force_login(member)
    assert client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": bad, "note": "x"}).status_code == 400
    s.refresh_from_db()
    assert s.status == Status.NEW


@pytest.mark.django_db
def test_withdrawn_submission_is_locked(client, member, student):
    s = make(student)
    s.record(Status.WITHDRAWN)
    client.force_login(member)
    html = client.get(f"/birlik/paylasim/{s.pk}/").content.decode()
    assert "artık güncellenemez" in html
    assert client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "x"}).status_code == 400
    s.refresh_from_db()
    assert s.status == Status.WITHDRAWN


@pytest.mark.django_db
def test_student_cannot_withdraw_after_union_reply(client, member, student):
    s = make(student)
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "Bakıyoruz."})
    client.force_login(student)
    client.post(f"/paylasimlarim/{s.pk}/geri-cek/")
    s.refresh_from_db()
    assert s.status == Status.IN_REVIEW


@pytest.mark.django_db
def test_member_can_open_photo_but_student_list_is_own_only(client, member, student, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    from django.core.files.base import ContentFile
    from PIL import Image
    import io
    buf = io.BytesIO(); Image.new("RGB", (20, 20)).save(buf, "JPEG")
    s = make(student, kind=Kind.ISSUE)
    s.photo.save("x.jpg", ContentFile(buf.getvalue()))
    client.force_login(member)
    assert client.get(f"/paylasimlarim/{s.pk}/fotograf/").status_code == 200
    # Üye kendi "Paylaşımlarım" sayfasında başkalarının paylaşımını görmez
    assert "Kütüphane geç kapansın" not in client.get("/paylasimlarim/").content.decode()
    assert client.get(f"/paylasimlarim/{s.pk}/").status_code == 404


# ---------- takvime ekleme ----------

def event_post(**kw):
    data = {"ev-title": "Açık hava sineması", "ev-date": "2027-05-21", "ev-start": "20:00", "ev-end": "22:00",
            "ev-location": "Avlu", "ev-description": "Film gecesi", "ev-note": ""}
    data.update(kw)
    return data


@pytest.mark.django_db
def test_chair_converts_event_idea(client, chair, student):
    s = make(student, kind=Kind.EVENT, title="Açık hava sineması", event_audience="tum")
    client.force_login(chair)
    response = client.post(f"/birlik/paylasim/{s.pk}/takvime-ekle/", event_post())
    assert response.status_code == 302
    event = Event.objects.get()
    assert event.source_submission == s and event.location == "Avlu" and event.created_by == chair
    s.refresh_from_db()
    assert s.status == Status.DONE
    assert "Önerin takvime alındı" in s.updates.last().note
    assert len(mail.outbox) == 1 and "Tamamlandı" in mail.outbox[0].subject
    assert AuditEntry.objects.get().action == AuditEntry.Action.EVENT
    # İkinci kez eklenemez
    client.post(f"/birlik/paylasim/{s.pk}/takvime-ekle/", event_post())
    assert Event.objects.count() == 1


@pytest.mark.django_db
def test_member_cannot_convert(client, member, student):
    s = make(student, kind=Kind.EVENT, event_audience="tum")
    client.force_login(member)
    assert "yalnızca Birlik yöneticisi" in client.get(f"/birlik/paylasim/{s.pk}/").content.decode()
    assert client.post(f"/birlik/paylasim/{s.pk}/takvime-ekle/", event_post()).status_code == 404
    assert not Event.objects.exists()


@pytest.mark.django_db
def test_convert_validates_times_and_kind(client, chair, student):
    s = make(student, kind=Kind.EVENT, event_audience="tum")
    client.force_login(chair)
    assert client.post(f"/birlik/paylasim/{s.pk}/takvime-ekle/", event_post(**{"ev-end": "19:00"})).status_code == 400
    issue = make(student, kind=Kind.ISSUE)
    client.post(f"/birlik/paylasim/{issue.pk}/takvime-ekle/", event_post())
    assert not Event.objects.exists()


# ---------- rehberlik ----------

@pytest.mark.django_db
def test_refer_to_guidance(client, member, student):
    s = make(student, is_anonymous=True)
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/rehberlik/")
    s.refresh_from_db()
    assert s.referred_at and s.referred_by == member
    assert AuditEntry.objects.get().action == AuditEntry.Action.GUIDANCE
    assert not mail.outbox  # öğrenciye otomatik e-posta gitmez
    client.post(f"/birlik/paylasim/{s.pk}/rehberlik/")  # ikinci kez kayıt oluşmaz
    assert AuditEntry.objects.count() == 1
    assert "Rehberlik servisine aktarıldı" in client.get(f"/birlik/paylasim/{s.pk}/").content.decode()


@pytest.mark.django_db
def test_audit_log_is_read_only_in_admin(client, member, student):
    s = make(student)
    s.record(Status.IN_REVIEW, "x", actor=member)
    from .models import log
    entry = log(member, AuditEntry.Action.STATUS, s, "İnceleniyor: x")
    admin = User.objects.create_superuser("yonetici@example.com", PW, full_name="Site Yöneticisi")
    client.force_login(admin)
    assert client.get("/yonetim/union/auditentry/").status_code == 200
    assert client.post(f"/yonetim/union/auditentry/{entry.pk}/delete/", {"post": "yes"}).status_code == 403
    assert AuditEntry.objects.filter(pk=entry.pk).exists()


@pytest.mark.django_db
def test_menu_highlights_only_panel_on_panel_detail(client, member, student):
    s = make(student)
    client.force_login(member)
    html = client.get(f"/birlik/paylasim/{s.pk}/").content.decode()
    assert html.count('aria-current="page"') == 2  # üst menü ve alt menüde yalnızca "Birlik"
    assert 'href="/birlik/" aria-current="page"' in html
    assert 'href="/paylasimlarim/" aria-current="page"' not in html



# ---------- panel bölümleri ----------

@pytest.mark.django_db
def test_dashboard_shows_stats_chart_and_oldest(client, member, student):
    from datetime import timedelta
    from django.utils import timezone
    old = make(student, title="Çok eski bekleyen")
    Submission.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=5))
    answered = make(student, title="Yanıtlanan")
    answered.record(Status.IN_REVIEW, "Bakıyoruz", actor=member)
    client.force_login(member)
    html = client.get("/birlik/").content.decode()
    assert "Çok eski bekleyen" in html  # en uzun bekleyenler
    assert 'class="wk-chart"' in html and "Tablo olarak göster" in html
    assert 'class="kpi warn"' in html  # 3 günden uzun bekleyen var
    assert "Yeni duyuru" not in html  # üye yönetici değil


@pytest.mark.django_db
def test_inbox_status_tabs_and_oldest_first(client, member, student):
    from datetime import timedelta
    from django.utils import timezone
    a = make(student, title="Daha eski")
    Submission.objects.filter(pk=a.pk).update(created_at=timezone.now() - timedelta(days=4))
    make(student, title="Daha yeni")
    done = make(student, title="Bitti")
    done.record(Status.DONE, "Oldu", actor=member)
    client.force_login(member)
    html = client.get("/birlik/paylasimlar/?sirala=eski").content.decode()
    assert html.index("Daha eski") < html.index("Daha yeni")
    assert 'class="wait late"' in html  # 4 gün bekleyen işaretli
    html = client.get("/birlik/paylasimlar/?durum=kapali").content.decode()
    assert "Bitti" in html and "Daha yeni" not in html


@pytest.mark.django_db
def test_detail_has_quick_replies(client, member, student):
    s = make(student)
    client.force_login(member)
    html = client.get(f"/birlik/paylasim/{s.pk}/").content.decode()
    assert "data-quick-replies" in html and "Yönetime ilettik" in html


@pytest.mark.django_db
def test_team_and_audit_pages(client, member, chair, student):
    s = make(student)
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "Bakıyoruz."})
    html = client.get("/birlik/ekip/").content.decode()
    assert "Ece Kaya" in html and "Can Bulut" in html and "Birlik yöneticisi" in html
    html = client.get("/birlik/islem-kaydi/?islem=durum").content.decode()
    assert "Durum değiştirdi" in html and "Kütüphane geç kapansın" in html
    assert "Duyurular" not in client.get("/birlik/islem-kaydi/").content.decode().split('class="panel-main"')[0].split("panel-nav")[1]


# ---------- aşama 5: duyuru ve etkinlik yönetimi ----------

@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/birlik/duyurular/", "/birlik/duyurular/yeni/", "/birlik/etkinlikler/", "/birlik/etkinlikler/yeni/"])
def test_management_is_admin_only(client, member, url):
    client.force_login(member)
    assert client.get(url).status_code == 404


@pytest.mark.django_db
def test_chair_manages_announcements(client, chair):
    from board.models import Announcement
    client.force_login(chair)
    r = client.post("/birlik/duyurular/yeni/", {"title": "Kantine ikinci kasa", "body": "Öğle arası sıralar kısalıyor.", "publish_at": "2020-01-01T09:00", "is_pinned": "on"})
    assert r.status_code == 302
    a = Announcement.objects.get()
    assert a.is_pinned and a.created_by == chair and a in Announcement.objects.current()
    r = client.post("/birlik/duyurular/yeni/", {"title": "Planlı", "body": "Sonra", "publish_at": "2099-01-01T09:00"})
    assert not Announcement.objects.get(title="Planlı") in Announcement.objects.current()
    client.post(f"/birlik/duyurular/{a.pk}/arsiv/")
    a.refresh_from_db()
    assert a.is_archived and not a.is_pinned
    client.post(f"/birlik/duyurular/{a.pk}/", {"title": "Kantine ikinci kasa açıldı", "body": "Güncel", "publish_at": "2020-01-01T09:00", "is_archived": ""})
    a.refresh_from_db()
    assert a.title.endswith("açıldı") and not a.is_archived
    client.post(f"/birlik/duyurular/{a.pk}/sil/")
    assert not Announcement.objects.filter(pk=a.pk).exists()
    actions = list(AuditEntry.objects.values_list("action", flat=True))
    assert {"duyuru_ekle", "duyuru_duzen", "duyuru_sil"} <= set(actions)
    # öğrenciler göremez yönetim sayfasını; ama yayımlanan duyuru ana sayfada
    html = client.get("/birlik/duyurular/").content.decode()
    assert "Planlandı" in html


@pytest.mark.django_db
def test_chair_manages_events_and_announces(client, chair, student):
    from board.models import Announcement
    client.force_login(chair)
    r = client.post("/birlik/etkinlikler/yeni/", {"title": "Münazara finali", "starts_at": "2099-03-01T14:00", "ends_at": "2099-03-01T16:30",
                                                 "location": "Konferans salonu", "description": "Herkes davetli", "announce": "on"})
    assert r.status_code == 302
    e = Event.objects.get()
    assert e.created_by == chair and e.location == "Konferans salonu"
    assert Announcement.objects.get().event == e  # duyuru da yayımlandı ve bağlandı
    # bitiş başlangıçtan önce olamaz
    r = client.post(f"/birlik/etkinlikler/{e.pk}/", {"title": "Münazara finali", "starts_at": "2099-03-01T14:00", "ends_at": "2099-03-01T13:00", "location": "Salon"})
    assert r.status_code == 200 and "ends_at" in r.context["form"].errors
    client.post(f"/birlik/etkinlikler/{e.pk}/", {"title": "Münazara büyük finali", "starts_at": "2099-03-01T14:00", "ends_at": "", "location": "Salon"})
    e.refresh_from_db()
    assert e.title == "Münazara büyük finali" and e.ends_at is None
    client.force_login(student)
    assert "Münazara büyük finali" in client.get("/takvim/?ay=2099-03").content.decode()
    client.force_login(chair)
    client.post(f"/birlik/etkinlikler/{e.pk}/sil/")
    assert not Event.objects.exists()
    assert AuditEntry.objects.filter(action="etk_sil").exists()


@pytest.mark.django_db
def test_chair_sees_management_tabs(client, chair):
    client.force_login(chair)
    html = client.get("/birlik/").content.decode()
    assert 'href="/birlik/duyurular/"' in html and 'href="/birlik/etkinlikler/"' in html and "Yeni duyuru" in html



# ---------- etkinlik iptali ----------

def _event(days, **kw):
    from datetime import timedelta
    from django.utils import timezone
    start = timezone.now() + timedelta(days=days)
    data = {"title": "Münazara finali", "location": "Konferans salonu", "starts_at": start, "ends_at": start + timedelta(hours=2)}
    data.update(kw)
    return Event.objects.create(**data)


@pytest.mark.django_db
def test_deleting_upcoming_event_announces_cancellation(client, chair, student):
    from board.models import Announcement
    e = _event(5)
    invite = Announcement.objects.create(title="Münazara finaline davetlisiniz", body="Gel", event=e, is_pinned=True)
    client.force_login(chair)
    page = client.get(f"/birlik/etkinlikler/{e.pk}/sil/").content.decode()
    assert 'name="announce" checked' in page
    r = client.post(f"/birlik/etkinlikler/{e.pk}/sil/", {"announce": "on", "reason": "Salon tadilatta."})
    assert r.status_code == 302
    assert not Event.objects.exists()
    cancel = Announcement.objects.get(title="Münazara finali", kind=Announcement.Kind.CANCELLED)
    assert cancel.body.startswith("Planlanan tarih: ")
    assert "\nYer: Konferans salonu\nNeden: Salon tadilatta." in cancel.body
    assert [k for k, _ in cancel.notice_lines] == ["Planlanan tarih", "Yer", "Neden"]
    assert cancel.created_by == chair
    invite.refresh_from_db()
    assert invite.is_archived and not invite.is_pinned  # eski davet arşivde
    # öğrenci ana sayfada iptali görür, daveti görmez
    client.force_login(student)
    home = client.get("/").content.decode()
    assert "İptal edildi" in home and "Münazara finali" in home and "davetlisiniz" not in home
    assert '<dt>Neden</dt><dd>Salon tadilatta.</dd>' in home
    entry = AuditEntry.objects.get(action="etk_sil")
    assert "iptal duyurusu yayımlandı" in entry.detail and "1 bağlı duyuru arşive alındı" in entry.detail


@pytest.mark.django_db
def test_delete_without_announcement(client, chair):
    from board.models import Announcement
    e = _event(5)
    client.force_login(chair)
    client.post(f"/birlik/etkinlikler/{e.pk}/sil/", {"reason": ""})  # kutu işaretsiz
    assert not Event.objects.exists() and not Announcement.objects.exists()


@pytest.mark.django_db
def test_deleting_past_event_never_announces(client, chair):
    from board.models import Announcement
    e = _event(-10)
    client.force_login(chair)
    assert "iptal duyurusu gitmez" in client.get(f"/birlik/etkinlikler/{e.pk}/sil/").content.decode()
    client.post(f"/birlik/etkinlikler/{e.pk}/sil/", {"announce": "on"})
    assert not Event.objects.exists() and not Announcement.objects.exists()


@pytest.mark.django_db
def test_cancelling_student_idea_event_notifies_student(client, chair, student):
    idea = make(student, kind=Kind.EVENT, title="Açık hava sineması", event_audience="tum")
    idea.record(Status.DONE, "Önerin takvime alındı!", actor=chair)
    e = _event(10, title="Açık hava sineması", location="Avlu", source_submission=idea)
    client.force_login(chair)
    client.post(f"/birlik/etkinlikler/{e.pk}/sil/", {"announce": "on", "reason": "Yağmur bekleniyor."})
    idea.refresh_from_db()
    assert idea.status == Status.DONE
    note = idea.updates.last().note
    assert "“Açık hava sineması” etkinliği iptal edildi" in note and "Yağmur bekleniyor." in note
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["deniz@stu.koc.k12.tr"]
    assert "Paylaşımına yeni bir not" in mail.outbox[0].subject


@pytest.mark.django_db
def test_member_cannot_delete_events(client, member):
    e = _event(5)
    client.force_login(member)
    assert client.get(f"/birlik/etkinlikler/{e.pk}/sil/").status_code == 404
    assert client.post(f"/birlik/etkinlikler/{e.pk}/sil/", {"announce": "on"}).status_code == 404
    assert Event.objects.exists()


# ---------- etkinlik erteleme ----------

def _dt(days, hour=14):
    from datetime import timedelta
    from django.utils import timezone
    return (timezone.localtime() + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)


@pytest.mark.django_db
def test_postpone_to_new_date(client, chair, student):
    from board.models import Announcement
    e = _event(5, starts_at=_dt(5), ends_at=_dt(5, 16))
    invite = Announcement.objects.create(title="Finale davetlisiniz", body="Gel", event=e)
    old = e.starts_at
    new = _dt(19)
    client.force_login(chair)
    assert "Etkinliği ertele" in client.get(f"/birlik/etkinlikler/{e.pk}/ertele/").content.decode()
    r = client.post(f"/birlik/etkinlikler/{e.pk}/ertele/", {"mode": "tarih", "starts_at": new.strftime("%Y-%m-%dT%H:%M"),
                                                          "location": "Spor salonu", "reason": "Salon tadilatta.", "announce": "on"})
    assert r.status_code == 302
    e.refresh_from_db()
    assert e.starts_at == new and e.ends_at == new + (_dt(5, 16) - _dt(5))  # süre korundu
    assert e.postponed_from == old and not e.date_tbd and e.location == "Spor salonu" and e.status_note == "Salon tadilatta."
    a = Announcement.objects.get(title="Münazara finali", kind=Announcement.Kind.POSTPONED)
    assert a.event == e
    assert [k for k, _ in a.notice_lines] == ["Yeni tarih", "Eski tarih", "Yer", "Neden"]
    assert "Yer: Spor salonu" in a.body and "Neden: Salon tadilatta." in a.body
    invite.refresh_from_db()
    assert invite.is_archived
    assert AuditEntry.objects.filter(action="etk_ertele").exists()
    # öğrenci tarafı
    client.force_login(student)
    html = client.get(f"/takvim/?ay={new:%Y-%m}").content.decode()
    assert "Münazara finali" in html and 'postponed' in html
    detail = client.get(f"/takvim/etkinlik/{e.pk}/").content.decode()
    assert "Bu etkinlik ertelendi." in detail and "Eski tarih:" in detail and "Salon tadilatta." in detail


@pytest.mark.django_db
def test_postpone_without_date_then_set_date(client, chair, student):
    from board.models import Announcement
    e = _event(5)
    client.force_login(chair)
    client.post(f"/birlik/etkinlikler/{e.pk}/ertele/", {"mode": "belirsiz", "location": e.location, "announce": "on"})
    e.refresh_from_db()
    assert e.date_tbd and e.postponed_from
    assert e not in Event.objects.upcoming() and e in Event.objects.date_tbd()
    tbd = Announcement.objects.get(title="Münazara finali", kind=Announcement.Kind.POSTPONED)
    assert tbd.body.startswith("Yeni tarih: Daha sonra duyurulacak\nEski tarih: ")
    # öğrenci takvimde ayrı bölümde görür, etkinlik sayfasında "daha sonra duyurulacak"
    client.force_login(student)
    cal = client.get("/takvim/").content.decode()
    assert "Ertelenen, tarihi belli olmayanlar" in cal and "Münazara finali" in cal.split("Ertelenen, tarihi belli olmayanlar")[1]
    assert "Daha sonra duyurulacak" in client.get(f"/takvim/etkinlik/{e.pk}/").content.decode()
    # yeni tarih belli oldu
    client.force_login(chair)
    page = client.get(f"/birlik/etkinlikler/{e.pk}/ertele/").content.decode()
    assert "Yeni tarih belirle" in page and 'value="belirsiz"' not in page
    new = _dt(25)
    client.post(f"/birlik/etkinlikler/{e.pk}/ertele/", {"mode": "tarih", "starts_at": new.strftime("%Y-%m-%dT%H:%M"), "location": e.location, "announce": "on"})
    e.refresh_from_db()
    assert not e.date_tbd and e.starts_at == new and e in Event.objects.upcoming()
    assert Announcement.objects.filter(title="Münazara finali", kind=Announcement.Kind.RESCHEDULED, is_archived=False).exists()
    tbd.refresh_from_db()
    assert tbd.is_archived  # eski erteleme duyurusu arşivde


@pytest.mark.django_db
def test_cancel_postponed_tbd_event(client, chair):
    from board.models import Announcement
    e = _event(5)
    client.force_login(chair)
    client.post(f"/birlik/etkinlikler/{e.pk}/ertele/", {"mode": "belirsiz", "location": e.location})
    assert "Ertelendi, yeni tarih belli değil" in client.get(f"/birlik/etkinlikler/{e.pk}/sil/").content.decode()
    client.post(f"/birlik/etkinlikler/{e.pk}/sil/", {"announce": "on"})
    assert not Event.objects.filter(pk=e.pk).exists()
    body = Announcement.objects.get(title="Münazara finali", kind=Announcement.Kind.CANCELLED).body
    assert "yeni bir tarihte de yapılmayacak" in body and "Planlanan tarih" not in body


@pytest.mark.django_db
@pytest.mark.parametrize("data,field", [
    ({"mode": "tarih", "starts_at": ""}, "starts_at"),
    ({"mode": "tarih", "starts_at": "2020-01-01T10:00"}, "starts_at"),
    ({"mode": "tarih", "starts_at": "2099-01-01T10:00", "ends_at": "2099-01-01T09:00"}, "ends_at"),
])
def test_postpone_validation(client, chair, data, field):
    e = _event(5)
    client.force_login(chair)
    r = client.post(f"/birlik/etkinlikler/{e.pk}/ertele/", {"location": "Salon", **data})
    assert r.status_code == 200 and field in r.context["form"].errors
    e.refresh_from_db()
    assert e.postponed_from is None


@pytest.mark.django_db
def test_postpone_notifies_idea_author_and_rules(client, chair, member, student):
    idea = make(student, kind=Kind.EVENT, title="Açık hava sineması", event_audience="tum")
    idea.record(Status.DONE, "Önerin takvime alındı!", actor=chair)
    e = _event(10, title="Açık hava sineması", location="Avlu", source_submission=idea)
    client.force_login(member)
    assert client.get(f"/birlik/etkinlikler/{e.pk}/ertele/").status_code == 404  # yalnızca yönetici
    client.force_login(chair)
    client.post(f"/birlik/etkinlikler/{e.pk}/ertele/", {"mode": "belirsiz", "location": "Avlu", "reason": "Yağmur."})
    assert "“Açık hava sineması” etkinliği ertelendi. Yeni tarih daha sonra duyurulacak." in idea.updates.last().note
    assert len(mail.outbox) == 1
    past = _event(-3)
    r = client.get(f"/birlik/etkinlikler/{past.pk}/ertele/")
    assert r.status_code == 302  # geçmiş etkinlik ertelenemez


# ---------- aşama 6: moderasyon ----------

from datetime import timedelta  # noqa: E402

from django.utils import timezone  # noqa: E402

from submissions.models import Restriction  # noqa: E402


@pytest.mark.django_db
def test_member_hides_with_reason_and_student_sees_it(client, member, student):
    s = make(student, title="Hakaret içeren paylaşım")
    client.force_login(member)
    # gerekçesiz gizlenemez
    r = client.post(f"/birlik/paylasim/{s.pk}/gizle/", {"reason": "  "})
    assert r.status_code == 400
    s.refresh_from_db()
    assert not s.is_hidden
    r = client.post(f"/birlik/paylasim/{s.pk}/gizle/", {"reason": "Bir öğretmeni adıyla hedef alıyor."})
    assert r.status_code == 302
    s.refresh_from_db()
    assert s.is_hidden and s.hidden_by == member and s.hidden_reason == "Bir öğretmeni adıyla hedef alıyor."
    assert AuditEntry.objects.filter(action="gizle", submission=s).exists()
    assert len(mail.outbox) == 1 and "Gizlendi" in mail.outbox[0].body and "adıyla hedef" in mail.outbox[0].body
    # panel: olağan listelerde ve sayaçta yok, "Gizlenenler" sekmesinde var
    assert "Hakaret içeren" not in client.get("/birlik/paylasimlar/").content.decode()
    assert "Hakaret içeren" not in client.get("/birlik/paylasimlar/?durum=hepsi").content.decode()
    assert "Hakaret içeren" in client.get("/birlik/paylasimlar/?durum=gizli").content.decode()
    assert client.get("/birlik/").context["stats"]["new"] == 0
    # gizlenen paylaşım yanıtlanamaz
    client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "x"})
    s.refresh_from_db()
    assert s.status == Status.NEW
    # öğrenci gerekçeyi görür, geri çekemez; paylaşım "sonuçlanan" tarafta
    client.force_login(student)
    page = client.get(f"/paylasimlarim/{s.pk}/").content.decode()
    assert "Paylaşımın gizlendi" in page and "adıyla hedef alıyor" in page and "Paylaşımı geri çek" not in page
    assert not s.is_open


@pytest.mark.django_db
def test_unhide_returns_submission(client, member, student):
    s = make(student)
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/gizle/", {"reason": "Yanlışlıkla."})
    client.post(f"/birlik/paylasim/{s.pk}/gizlemeyi-kaldir/")
    s.refresh_from_db()
    assert not s.is_hidden and s.hidden_reason == ""
    assert AuditEntry.objects.filter(action="gizle_kaldir").exists()
    assert "Kütüphane geç kapansın" in client.get("/birlik/paylasimlar/").content.decode()


@pytest.mark.django_db
def test_restriction_admin_only_and_blocks_posting(client, member, chair, student):
    s = make(student)
    client.force_login(member)
    assert client.post(f"/birlik/paylasim/{s.pk}/kisitla/", {"length": "1g", "reason": "x"}).status_code == 404
    assert client.get("/birlik/kisitlamalar/").status_code == 404
    client.force_login(chair)
    assert client.post(f"/birlik/paylasim/{s.pk}/kisitla/", {"length": "1g", "reason": ""}).status_code == 400
    assert client.post(f"/birlik/paylasim/{s.pk}/kisitla/", {"length": "5g", "reason": "x"}).status_code == 400  # geçersiz süre
    before = timezone.now()
    client.post(f"/birlik/paylasim/{s.pk}/kisitla/", {"length": "1g", "reason": "Aynı şikâyeti 10 kez gönderdi."})
    r = Restriction.objects.get()
    assert r.user == student and r.created_by == chair and r.is_active
    assert timedelta(hours=23, minutes=59) < r.ends_at - before < timedelta(days=1, minutes=1)
    assert AuditEntry.objects.filter(action="kisitla", submission=s).exists()
    assert mail.outbox[-1].to == [student.email] and "Aynı şikâyeti" in mail.outbox[-1].body
    assert "Aynı şikâyeti" in client.get("/birlik/kisitlamalar/").content.decode()
    # öğrenci yeni paylaşım gönderemez ama siteyi kullanır
    client.force_login(student)
    page = client.get("/paylas/").content.decode()
    assert "tarihine kadar yeni paylaşım gönderemezsin" in page and "Aynı şikâyeti" in page
    client.post("/paylas/diger/", {"title": "Yeni deneme", "body": "Metin"})
    assert Submission.objects.filter(author=student).count() == 1
    assert client.get(f"/paylasimlarim/{s.pk}/").status_code == 200
    # yönetici erken kaldırır, öğrenci yeniden paylaşabilir
    client.force_login(chair)
    client.post(f"/birlik/kisitlamalar/{r.pk}/kaldir/")
    r.refresh_from_db()
    assert not r.is_active and r.lifted_by == chair
    assert AuditEntry.objects.filter(action="kisit_kaldir").exists()
    client.force_login(student)
    client.post("/paylas/diger/", {"title": "Yeni deneme", "body": "Metin"})
    assert Submission.objects.filter(author=student).count() == 2


@pytest.mark.django_db
@pytest.mark.parametrize("length,delta", [
    ("1s", timedelta(hours=1)), ("8s", timedelta(hours=8)), ("3g", timedelta(days=3)), ("7g", timedelta(days=7)),
    ("15g", timedelta(days=15)), ("1a", timedelta(days=30)), ("2a", timedelta(days=60)),
])
def test_restriction_lengths(student, length, delta):
    r = Restriction.objects.create(user=student, length=length, reason="x")
    assert r.ends_at - r.starts_at == delta


@pytest.mark.django_db
def test_expired_restriction_does_not_block(student):
    Restriction.objects.create(user=student, length="1s", reason="x", starts_at=timezone.now() - timedelta(hours=2))
    assert Restriction.objects.active_for(student) is None


@pytest.mark.django_db
def test_restricting_anonymous_sender_keeps_identity_hidden(client, chair, student):
    named = make(student, title="Adlı paylaşım")
    anon = make(student, title="Gizli paylaşım", is_anonymous=True)
    client.force_login(chair)
    client.post(f"/birlik/paylasim/{anon.pk}/kisitla/", {"length": "1g", "reason": "Kural ihlali."})
    page = client.get("/birlik/kisitlamalar/").content.decode()
    assert "Gizli gönderen" in page and "Deniz" not in page
    # başka bir paylaşımda (adlı) bu kısıtlama gösterilmez: aynı kişi olduğu anlaşılmasın
    assert "yeni paylaşım gönderemiyor" not in client.get(f"/birlik/paylasim/{named.pk}/").content.decode()
    assert "yeni paylaşım gönderemiyor" in client.get(f"/birlik/paylasim/{anon.pk}/").content.decode()
    assert "Deniz" not in AuditEntry.objects.get(action="kisitla").detail


@pytest.mark.django_db
def test_union_members_cannot_be_restricted(client, chair, member):
    s = make(member)
    client.force_login(chair)
    client.post(f"/birlik/paylasim/{s.pk}/kisitla/", {"length": "1g", "reason": "x"})
    assert not Restriction.objects.exists()


@pytest.mark.django_db
def test_identity_reveal_only_superuser_with_reason(client, chair, student):
    anon = make(student, title="Gizli paylaşım", is_anonymous=True)
    url = f"/yonetim/submissions/submission/{anon.pk}/kimlik/"
    staff = User.objects.create_user("staff@example.com", PW, full_name="Personel", is_staff=True)
    client.force_login(staff)
    assert client.get(url).status_code == 403
    admin = User.objects.create_superuser("admin@example.com", PW, full_name="Site Yöneticisi")
    client.force_login(admin)
    change = client.get(f"/yonetim/submissions/submission/{anon.pk}/change/").content.decode()
    assert "Kimliği aç" in change and "deniz@" not in change
    r = client.post(url, {"reason": "kısa", "confirm": "on"})
    assert "deniz@" not in r.content.decode() and not AuditEntry.objects.filter(action="kimlik").exists()
    r = client.post(url, {"reason": "Kendine zarar verme riski içeren bir paylaşım; rehberlik istedi."})
    assert "deniz@" not in r.content.decode()  # onay kutusu işaretlenmedi
    r = client.post(url, {"reason": "Kendine zarar verme riski içeren bir paylaşım; rehberlik istedi.", "confirm": "on"})
    html = r.content.decode()
    assert "Deniz Yılmaz" in html and "deniz@stu.koc.k12.tr" in html
    entry = AuditEntry.objects.get(action="kimlik")
    assert entry.actor == admin and entry.submission == anon and "rehberlik" in entry.detail
    # Birlik panelinde kayıt görünür ama gerekçesi görünmez
    client.force_login(chair)
    audit = client.get("/birlik/islem-kaydi/").content.decode()
    assert "Gizli gönderenin kimliğini açtı" in audit and "Kendine zarar" not in audit
    # adlı paylaşımda kimlik açma sayfası yok
    client.force_login(admin)
    assert client.get(f"/yonetim/submissions/submission/{make(student).pk}/kimlik/").status_code == 404


@pytest.mark.django_db
def test_response_promise_shown_to_students(client, student):
    client.force_login(student)
    assert "en geç 3 gün içinde" in client.get("/").content.decode()
    s = make(student)
    assert "en geç 3 gün içinde ilk yanıtı" in client.get(f"/paylasimlarim/{s.pk}/").content.decode()


# ---------- yazışma, okunmamış yanıt, üstlenme, iç not, değerlendirme, hatırlatma ----------

from django.core.management import call_command  # noqa: E402

from submissions.models import Feedback  # noqa: E402

from .models import InternalNote  # noqa: E402


@pytest.mark.django_db
def test_student_reply_and_union_sees_it(client, member, student):
    s = make(student, is_anonymous=True)
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "Hangi katta?"})
    client.force_login(student)
    r = client.post(f"/paylasimlarim/{s.pk}/yanit/", {"note": "2. kattaki lavabo."})
    assert r.status_code == 302
    s.refresh_from_db()
    assert s.awaits_union and s.status == Status.IN_REVIEW
    u = s.updates.last()
    assert u.from_student and u.actor is None and u.note == "2. kattaki lavabo."
    # panel: "Öğrenci yazdı" sekmesinde; gizli gönderende ad görünmez
    client.force_login(member)
    assert "Kütüphane geç kapansın" in client.get("/birlik/paylasimlar/?durum=yazdi").content.decode()
    page = client.get(f"/birlik/paylasim/{s.pk}/").content.decode()
    assert "2. kattaki lavabo." in page and "Öğrencinin yanıtı" in page and "Deniz" not in page
    assert client.get("/birlik/").context["stats"]["awaiting"] == 1
    # Birlik yanıtlayınca bekleme biter
    client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "ayni", "note": "Teşekkürler, bakıyoruz."})
    s.refresh_from_db()
    assert not s.awaits_union
    assert "Kütüphane geç kapansın" not in client.get("/birlik/paylasimlar/?durum=yazdi").content.decode()


@pytest.mark.django_db
def test_student_reply_rules(client, member, chair, student):
    s = make(student)
    client.force_login(student)
    assert client.post(f"/paylasimlarim/{s.pk}/yanit/", {"note": " "}).status_code == 400
    for i in range(3):
        client.post(f"/paylasimlarim/{s.pk}/yanit/", {"note": f"Ek {i}"})
    client.post(f"/paylasimlarim/{s.pk}/yanit/", {"note": "Dördüncü"})
    assert s.updates.filter(from_student=True).count() == 3  # Birliği beklemeden en fazla 3
    assert "Birliğin yanıtını bekle" in client.get(f"/paylasimlarim/{s.pk}/").content.decode()
    # kapalı paylaşıma yanıt yazılamaz
    other = make(student, title="Kapalı")
    other.record(Status.DONE, "Tamam", actor=member)
    client.post(f"/paylasimlarim/{other.pk}/yanit/", {"note": "x"})
    assert not other.updates.filter(from_student=True).exists()
    # başkasının paylaşımına yazılamaz
    client.force_login(member)
    assert client.post(f"/paylasimlarim/{s.pk}/yanit/", {"note": "x"}).status_code == 404


@pytest.mark.django_db
def test_unread_badge_and_marking_read(client, member, student):
    s = make(student, title="Okunmamış deneme")
    client.force_login(student)
    assert client.get("/").context["STUDENT_UNREAD"] == 0
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "Bakıyoruz."})
    client.force_login(student)
    home = client.get("/")
    assert home.context["STUDENT_UNREAD"] == 1
    assert "Yeni yanıt" in client.get("/paylasimlarim/").content.decode()
    page = client.get(f"/paylasimlarim/{s.pk}/").content.decode()
    assert 'class="fresh"' in page  # yeni gelen yanıt işaretli
    assert client.get("/").context["STUDENT_UNREAD"] == 0
    assert 'class="fresh"' not in client.get(f"/paylasimlarim/{s.pk}/").content.decode()


@pytest.mark.django_db
def test_claim_release_takeover_and_autoclaim(client, member, chair, student):
    s = make(student)
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/ustlen/")
    s.refresh_from_db()
    assert s.assignee == member
    client.force_login(chair)
    page = client.get(f"/birlik/paylasim/{s.pk}/").content.decode()
    assert "Ece Kaya</b> bu paylaşımla ilgileniyor" in page
    client.post(f"/birlik/paylasim/{s.pk}/ustlen/")  # devral
    s.refresh_from_db()
    assert s.assignee == chair
    assert "Ece Kaya yerine" in AuditEntry.objects.filter(action="ustlen").first().detail
    client.post(f"/birlik/paylasim/{s.pk}/ustlen/")  # bırak
    s.refresh_from_db()
    assert s.assignee is None and AuditEntry.objects.filter(action="birak").exists()
    assert "Kütüphane" in client.get("/birlik/paylasimlar/?kim=sahipsiz").content.decode()
    # ilk yanıtı yazan üstlenir
    client.force_login(member)
    client.post(f"/birlik/paylasim/{s.pk}/durum/", {"status": "inceleniyor", "note": "Bakıyorum."})
    s.refresh_from_db()
    assert s.assignee == member
    assert "Kütüphane" in client.get("/birlik/paylasimlar/?kim=ben").content.decode()


@pytest.mark.django_db
def test_internal_notes_never_reach_student(client, member, student):
    s = make(student)
    client.force_login(member)
    assert client.post(f"/birlik/paylasim/{s.pk}/ic-not/", {"body": ""}).status_code == 400
    client.post(f"/birlik/paylasim/{s.pk}/ic-not/", {"body": "Müdür yardımcısına sordum, cuma dönecek."})
    assert InternalNote.objects.get().author == member
    assert "Müdür yardımcısına" in client.get(f"/birlik/paylasim/{s.pk}/").content.decode()
    assert len(mail.outbox) == 0
    s.refresh_from_db()
    assert s.union_activity_at is None  # öğrenciye "yeni yanıt" sayılmaz
    client.force_login(student)
    assert "Müdür yardımcısına" not in client.get(f"/paylasimlarim/{s.pk}/").content.decode()


@pytest.mark.django_db
def test_feedback_yes_and_no(client, member, student):
    a = make(student, kind=Kind.ISSUE, title="Sorun A")
    b = make(student, title="Öneri B")
    for s in (a, b):
        s.record(Status.DONE, "Çözüldü.", actor=member)
    client.force_login(student)
    assert "Sorunun çözüldü mü?" in client.get(f"/paylasimlarim/{a.pk}/").content.decode()
    assert "Birliğin yanıtı işine yaradı mı?" in client.get(f"/paylasimlarim/{b.pk}/").content.decode()
    client.post(f"/paylasimlarim/{a.pk}/degerlendir/", {"answer": "evet"})
    client.post(f"/paylasimlarim/{b.pk}/degerlendir/", {"answer": "hayir", "comment": "Hâlâ aynı."})
    a.refresh_from_db(); b.refresh_from_db()
    assert a.feedback == Feedback.YES and not a.awaits_union
    assert b.feedback == Feedback.NO and b.awaits_union and b.updates.last().note == "Hâlâ aynı."
    assert "Sorunun çözüldü mü?" not in client.get(f"/paylasimlarim/{a.pk}/").content.decode()
    client.force_login(member)
    stats = client.get("/birlik/").context["stats"]
    assert stats["fb_yes"] == 1 and stats["fb_no"] == 1
    assert "Öğrenci memnun değil" in client.get("/birlik/paylasimlar/?durum=yazdi").content.decode()
    # Birlik yeniden açınca değerlendirme sıfırlanır; tekrar kapanınca yeniden sorulur
    client.post(f"/birlik/paylasim/{b.pk}/durum/", {"status": "inceleniyor", "note": "Yeniden bakıyoruz."})
    b.refresh_from_db()
    assert b.feedback == "" and not b.asks_feedback
    b.record(Status.DONE, "Şimdi oldu.", actor=member)
    assert b.asks_feedback


@pytest.mark.django_db
def test_reminder_command(client, member, chair, student, settings):
    settings.UNION_RESPONSE_TARGET_DAYS = 3
    now = timezone.now()
    old = make(student, title="İki gündür bekleyen")
    Submission.objects.filter(pk=old.pk).update(created_at=now - timedelta(days=2, hours=1))
    make(student, title="Bugün gelen")
    mine = make(student, title="Üstlenilmiş eski")
    Submission.objects.filter(pk=mine.pk).update(created_at=now - timedelta(days=4), assignee=member)
    call_command("hatirlat")
    by_to = {m.to[0]: m.body for m in mail.outbox}
    assert set(by_to) == {member.email, chair.email}
    assert "İki gündür bekleyen" in by_to[chair.email] and "Üstlenilmiş eski" not in by_to[chair.email]
    assert "Üstlenilmiş eski" in by_to[member.email] and "süre doldu" in by_to[member.email]
    assert "Bugün gelen" not in by_to[member.email]
    # aynı gün ikinci çalıştırma tekrar göndermez
    mail.outbox.clear()
    call_command("hatirlat")
    assert mail.outbox == []


def test_sample_data_command_adds_and_removes_only_its_own(student):
    call_command("ornek_paylasim")
    call_command("ornek_paylasim")  # ikinci kez çalışınca çoğalmaz
    sample = Submission.objects.filter(author__email__startswith="ornek.")
    assert sample.count() == 10
    assert sample.filter(feedback=Feedback.NO).count() == 1
    assert sample.awaiting_union().count() == 2
    assert InternalNote.objects.filter(submission__in=sample).count() == 3
    deniz = get_user_model().objects.get(email="ornek.deniz@stu.koc.k12.tr")
    assert sorted(s.title for s in Submission.objects.unread_by_student(deniz)) == [
        "Kulüp odası anahtarı", "Kütüphanede ısıtma çalışmıyor",
    ]
    from board.models import Announcement
    assert Announcement.objects.for_user(deniz).filter(is_private=True).count() == 1
    call_command("ornek_paylasim", "--sil")
    assert not Announcement.objects.filter(is_private=True).exists()
    assert not get_user_model().objects.filter(email__startswith="ornek.").exists()
    assert not Submission.objects.filter(author__email__startswith="ornek.").exists()
    assert get_user_model().objects.filter(pk=student.pk).exists()


# ---------- özel duyurular ----------

from board.models import Announcement, AnnouncementRecipient  # noqa: E402


def _ann_post(client, recipients, **extra):
    data = {
        "title": "Voleybol turnuvası takımları", "body": "Takım kaptanları cuma 12.30'da spor salonunda toplanıyor.",
        "publish_at": timezone.localtime().strftime("%Y-%m-%dT%H:%M"), "audience": "ozel",
        "recipients": [u.pk for u in recipients], "notify_by_email": "on",
    }
    data.update(extra)
    return client.post("/birlik/duyurular/yeni/", data)


@pytest.mark.django_db
def test_private_announcement_only_recipients_see_it(client, chair, member, student):
    other = user("mert@stu.koc.k12.tr", "Mert Şahin", grade="12")
    client.force_login(chair)
    assert _ann_post(client, [student]).status_code == 302
    a = Announcement.objects.get()
    assert a.is_private and list(a.recipients.all()) == [student]

    # Alıcı: ana sayfada ve duyurularda "Sana özel" etiketiyle görür
    client.force_login(student)
    for url in ["/", "/duyurular/"]:
        html = client.get(url).content.decode()
        assert "Voleybol turnuvası takımları" in html and "Sana özel" in html
    # Başkası (Birlik üyesi dahil) öğrenci sayfalarında görmez; panelin genel bakışında da çıkmaz
    for viewer in (other, member):
        client.force_login(viewer)
        for url in ["/", "/duyurular/"]:
            assert "Voleybol turnuvası" not in client.get(url).content.decode()
    # Genel bakıştaki "Yayındaki duyurular" yalnızca herkese açık olanları listeler
    # (işlem kaydında başlık ve alıcı sayısı görünür, alıcıların adları görünmez)
    html = client.get("/birlik/").content.decode()
    assert "<b>Voleybol turnuvası takımları</b>" not in html and "Deniz Yılmaz" not in html
    # Yönetici panelde alıcı sayısıyla görür
    client.force_login(chair)
    html = client.get("/birlik/duyurular/").content.decode()
    assert "Özel · 1 öğrenci" in html and "E-posta gönderildi" in html


@pytest.mark.django_db
def test_private_announcement_email_each_recipient_separately(client, chair, student):
    other = user("mert@stu.koc.k12.tr", "Mert Şahin", grade="12")
    client.force_login(chair)
    _ann_post(client, [student, other])
    assert len(mail.outbox) == 2
    assert sorted(m.to[0] for m in mail.outbox) == ["deniz@stu.koc.k12.tr", "mert@stu.koc.k12.tr"]
    m = mail.outbox[0]
    assert "Sana özel duyuru: Voleybol turnuvası takımları" in m.subject
    assert "spor salonunda" in m.body and "/duyurular/#duyuru-" in m.body
    assert "mert@" not in m.body and "deniz@" not in m.body  # alıcılar birbirini görmez
    assert AuditEntry.objects.filter(action=AuditEntry.Action.ANN_CREATE, detail__contains="özel: 2 öğrenci").exists()

    # Düzenleyince eskilere yeniden gitmez; yeni eklenen alıcıya gider, çıkarılan görmez olur
    third = user("zeynep@stu.koc.k12.tr", "Zeynep Aydın", grade="hazirlik")
    a = Announcement.objects.get()
    mail.outbox.clear()
    client.post(f"/birlik/duyurular/{a.pk}/", {
        "title": a.title, "body": a.body, "publish_at": timezone.localtime(a.publish_at).strftime("%Y-%m-%dT%H:%M"),
        "audience": "ozel", "recipients": [student.pk, third.pk], "notify_by_email": "on",
    })
    assert [m.to[0] for m in mail.outbox] == ["zeynep@stu.koc.k12.tr"]
    assert set(a.recipients.all()) == {student, third}
    assert AnnouncementRecipient.objects.get(announcement=a, user=student).emailed_at is not None


@pytest.mark.django_db
def test_private_announcement_without_email_and_validation(client, chair, student):
    client.force_login(chair)
    r = _ann_post(client, [])
    assert r.status_code == 200 and "En az bir öğrenci seç." in r.content.decode()
    assert not Announcement.objects.exists()
    _ann_post(client, [student], notify_by_email="")
    assert Announcement.objects.get().is_private and not mail.outbox


@pytest.mark.django_db
def test_scheduled_private_announcement_emails_when_published(client, chair, student):
    client.force_login(chair)
    later = timezone.localtime() + timedelta(hours=2)
    _ann_post(client, [student], publish_at=later.strftime("%Y-%m-%dT%H:%M"))
    assert not mail.outbox
    a = Announcement.objects.get()
    client.force_login(student)
    assert "Voleybol" not in client.get("/duyurular/").content.decode()  # henüz yayında değil
    call_command("duyuru_bildir")
    assert not mail.outbox
    Announcement.objects.filter(pk=a.pk).update(publish_at=timezone.now() - timedelta(minutes=1))
    call_command("duyuru_bildir")
    call_command("duyuru_bildir")  # ikinci kez göndermez
    assert [m.to[0] for m in mail.outbox] == ["deniz@stu.koc.k12.tr"]


@pytest.mark.django_db
def test_switching_to_everyone_drops_recipients(client, chair, student, member):
    client.force_login(chair)
    _ann_post(client, [student])
    a = Announcement.objects.get()
    client.post(f"/birlik/duyurular/{a.pk}/", {
        "title": a.title, "body": a.body, "publish_at": timezone.localtime(a.publish_at).strftime("%Y-%m-%dT%H:%M"),
        "audience": "herkes", "recipients": [student.pk],
    })
    a.refresh_from_db()
    assert not a.is_private and not a.recipients.exists()
    client.force_login(member)
    assert "Voleybol turnuvası" in client.get("/duyurular/").content.decode()


@pytest.mark.django_db
def test_student_search_is_admin_only_and_school_accounts_only(client, chair, member, student):
    User.objects.create_user("veli@gmail.com", PW, full_name="Deniz Veli")
    gone = user("deniz.eski@stu.koc.k12.tr", "Deniz Eski")
    gone.is_active = False
    gone.save()
    client.force_login(member)
    assert client.get("/birlik/duyurular/ogrenci-ara/?q=deniz").status_code == 404
    client.force_login(chair)
    res = client.get("/birlik/duyurular/ogrenci-ara/?q=deniz").json()["results"]
    assert [r["email"] for r in res] == ["deniz@stu.koc.k12.tr"]
    assert res[0]["grade"] == "10. sınıf"
    assert client.get("/birlik/duyurular/ogrenci-ara/?q=d").json()["results"] == []
    pasted = "deniz@stu.koc.k12.tr, ece@stu.koc.k12.tr\nyok@stu.koc.k12.tr"
    res = client.get("/birlik/duyurular/ogrenci-ara/", {"q": pasted}).json()["results"]
    assert sorted(r["email"] for r in res) == ["deniz@stu.koc.k12.tr", "ece@stu.koc.k12.tr"]
    # Okul dışı hesap alıcı yapılamaz
    outsider = User.objects.get(email="veli@gmail.com")
    r = _ann_post(client, [outsider])
    assert r.status_code == 200 and not Announcement.objects.exists()
