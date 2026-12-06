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
