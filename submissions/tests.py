"""Paylaşım akışı: oluşturma, doğrulama, günlük sınır, gizlilik, geri çekme, fotoğraf."""
import io
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from .models import Kind, Status, Submission, SubmissionUpdate, Topic

User = get_user_model()
PASSWORD = "Kantin-Sirasi-2026"


@pytest.fixture
def student(db):
    return User.objects.create_user("deniz@stu.koc.k12.tr", PASSWORD, full_name="Deniz Yılmaz", grade="10")


@pytest.fixture
def other(db):
    return User.objects.create_user("ece@stu.koc.k12.tr", PASSWORD, full_name="Ece Kaya", grade="11")


@pytest.fixture
def signed_in(client, student):
    client.force_login(student)
    return client


@pytest.fixture(autouse=True)
def _media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


def topic():
    return Topic.objects.get(name_tr="Yemekhane")


def jpeg_with_gps(size=(800, 600)):
    """Konum (GPS) bilgisi içeren bir JPEG üretir."""
    image = Image.new("RGB", size, (30, 90, 200))
    exif = Image.Exif()
    exif[0x010F] = "Telefon Markası"  # Make
    gps = {1: "N", 2: (41.0, 2.0, 30.0), 3: "E", 4: (29.0, 1.0, 10.0)}
    exif[0x8825] = gps  # GPSInfo
    buf = io.BytesIO()
    image.save(buf, "JPEG", exif=exif)
    return buf.getvalue()


def make(author, **kw):
    data = {"kind": Kind.OTHER, "title": "Başlık", "body": "Açıklama"}
    data.update(kw)
    s = Submission.objects.create(author=author, **data)
    s.updates.create(status=Status.NEW)
    return s


# ---------- giriş gerektirir ----------

@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/paylas/", "/paylas/sorun/", "/paylasimlarim/"])
def test_pages_require_login(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert response["Location"].startswith("/hesap/login/")


# ---------- oluşturma ----------

@pytest.mark.django_db
def test_create_issue(signed_in, student):
    response = signed_in.post("/paylas/sorun/", {"topic": topic().pk, "title": "  Kantin   sırası çok uzun ", "body": "Öğle arası 15 dakika sürüyor."})
    s = Submission.objects.get()
    assert response.status_code == 302 and response["Location"] == f"/paylasimlarim/{s.pk}/"
    assert (s.author, s.kind, s.status, s.title) == (student, Kind.ISSUE, Status.NEW, "Kantin sırası çok uzun")
    assert s.topic.name_tr == "Yemekhane"
    assert list(s.updates.values_list("status", flat=True)) == [Status.NEW]


@pytest.mark.django_db
def test_issue_requires_topic(signed_in):
    response = signed_in.post("/paylas/sorun/", {"title": "Başlık", "body": "Açıklama"})
    assert response.status_code == 200
    assert "topic" in response.context["form"].errors
    assert not Submission.objects.exists()


@pytest.mark.django_db
def test_create_event_idea(signed_in):
    signed_in.post("/paylas/etkinlik/", {"title": "Açık hava sineması", "body": "Bahar şenliğinde.", "event_when": "Mayıs",
                                        "event_audience": "tum", "event_wants_to_help": "on"})
    s = Submission.objects.get()
    assert s.kind == Kind.EVENT and s.event_wants_to_help and s.event_audience == "tum" and s.event_when == "Mayıs"


@pytest.mark.django_db
def test_sponsorship_requires_business_and_reason(signed_in):
    response = signed_in.post("/paylas/sponsorluk/", {"title": "Kitap kafe", "body": "Sponsor olabilir."})
    assert {"sponsor_business", "sponsor_reason"} <= set(response.context["form"].errors)
    signed_in.post("/paylas/sponsorluk/", {"title": "Kitap kafe", "body": "Sponsor olabilir.", "sponsor_business": "Sayfa Arası",
                                          "sponsor_reason": "Öğrencilerin uğrak yeri.", "sponsor_contact": "Sahibi Selin Hanım"})
    s = Submission.objects.get()
    assert s.sponsor_contact == "Sahibi Selin Hanım"


@pytest.mark.django_db
def test_fields_of_other_kinds_are_ignored(signed_in):
    signed_in.post("/paylas/diger/", {"title": "Kütüphane", "body": "Geç kapansın.", "sponsor_business": "Sızdırılmış alan", "topic": topic().pk})
    s = Submission.objects.get()
    assert s.sponsor_business == "" and s.topic is None


@pytest.mark.django_db
def test_unknown_kind_is_404(signed_in):
    assert signed_in.get("/paylas/bilinmeyen/").status_code == 404


@pytest.mark.django_db
def test_title_and_body_length_limits(signed_in):
    response = signed_in.post("/paylas/diger/", {"title": "x" * 81, "body": "y" * 1001})
    errors = response.context["form"].errors
    assert "title" in errors and "body" in errors


@pytest.mark.django_db
def test_anonymous_flag_is_saved(signed_in):
    signed_in.post("/paylas/diger/", {"title": "Başlık", "body": "Açıklama", "is_anonymous": "on"})
    assert Submission.objects.get().is_anonymous


# ---------- günlük sınır ----------

@pytest.mark.django_db
def test_daily_limit(signed_in, student, settings):
    settings.SUBMISSIONS_DAILY_LIMIT = 3
    for i in range(3):
        signed_in.post("/paylas/diger/", {"title": f"Başlık {i}", "body": "Açıklama"})
    assert Submission.objects.count() == 3
    response = signed_in.post("/paylas/diger/", {"title": "Dördüncü", "body": "Açıklama"})
    assert response.status_code == 200
    assert Submission.objects.count() == 3
    assert "Bugünkü paylaşım hakkın doldu" in response.content.decode()


@pytest.mark.django_db
def test_daily_limit_resets_next_day(signed_in, student, settings):
    settings.SUBMISSIONS_DAILY_LIMIT = 1
    old = make(student)
    Submission.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=1))
    signed_in.post("/paylas/diger/", {"title": "Bugün", "body": "Açıklama"})
    assert Submission.objects.count() == 2


@pytest.mark.django_db
def test_withdrawn_submissions_still_count_towards_limit(signed_in, student, settings):
    settings.SUBMISSIONS_DAILY_LIMIT = 1
    s = make(student)
    signed_in.post(f"/paylasimlarim/{s.pk}/geri-cek/")
    signed_in.post(f"/paylas/{Kind.OTHER}/", {"title": "Yeni", "body": "Açıklama"})
    assert Submission.objects.count() == 1


# ---------- görünürlük ve gizlilik ----------

@pytest.mark.django_db
def test_list_shows_only_own_submissions(signed_in, student, other):
    make(student, title="Benim paylaşımım")
    make(other, title="Başkasının paylaşımı")
    html = signed_in.get("/paylasimlarim/").content.decode()
    assert "Benim paylaşımım" in html and "Başkasının paylaşımı" not in html


@pytest.mark.django_db
def test_cannot_open_someone_elses_submission(signed_in, other):
    theirs = make(other)
    assert signed_in.get(f"/paylasimlarim/{theirs.pk}/").status_code == 404
    assert signed_in.post(f"/paylasimlarim/{theirs.pk}/geri-cek/").status_code == 404
    assert signed_in.get(f"/paylasimlarim/{theirs.pk}/fotograf/").status_code == 404


@pytest.mark.django_db
def test_sender_hidden_from_others_when_anonymous(student, other):
    s = make(student, is_anonymous=True)
    assert s.sender_for(student) == student  # kendisi görür
    assert s.sender_for(other) is None  # Birlik üyesi dahil başkası görmez
    assert s.sender_for(None) is None
    s.is_anonymous = False
    assert s.sender_for(other) == student


@pytest.mark.django_db
def test_admin_does_not_reveal_anonymous_sender(client, student):
    admin = User.objects.create_superuser("yonetici@example.com", PASSWORD, full_name="Site Yöneticisi")
    s = make(student, is_anonymous=True, title="Gizli konu")
    client.force_login(admin)
    for url in ["/yonetim/submissions/submission/", f"/yonetim/submissions/submission/{s.pk}/change/"]:
        html = client.get(url).content.decode()
        assert "Gizli gönderen" in html
        assert "Deniz Yılmaz" not in html and "deniz@stu.koc.k12.tr" not in html


# ---------- geri çekme ----------

@pytest.mark.django_db
def test_withdraw_new_submission(signed_in, student):
    s = make(student)
    response = signed_in.post(f"/paylasimlarim/{s.pk}/geri-cek/")
    assert response.status_code == 302
    s.refresh_from_db()
    assert s.status == Status.WITHDRAWN and not s.is_open
    assert s.updates.last().status == Status.WITHDRAWN


@pytest.mark.django_db
def test_cannot_withdraw_after_review_started(signed_in, student):
    s = make(student)
    s.record(Status.IN_REVIEW, "Bakıyoruz.")
    signed_in.post(f"/paylasimlarim/{s.pk}/geri-cek/")
    s.refresh_from_db()
    assert s.status == Status.IN_REVIEW


@pytest.mark.django_db
def test_withdraw_requires_post(signed_in, student):
    s = make(student)
    assert signed_in.get(f"/paylasimlarim/{s.pk}/geri-cek/").status_code == 405


# ---------- aşama çubuğu ----------

@pytest.mark.django_db
def test_progress_steps(student):
    s = make(student)
    assert [(c, st) for c, _, st in s.progress_steps()] == [
        ("yeni", "current"), ("inceleniyor", "todo"), ("iletildi", "todo"), ("tamamlandi", "todo")]
    s.record(Status.IN_REVIEW)
    s.record(Status.REJECTED, "Gerekçe")
    assert [(c, st) for c, _, st in s.progress_steps()] == [("yeni", "done"), ("inceleniyor", "done"), ("reddedildi", "current")]


@pytest.mark.django_db
def test_detail_page_shows_timeline_and_status(signed_in, student):
    s = make(student, title="Kantin sırası")
    s.record(Status.IN_REVIEW, "Kantin işletmesiyle görüşüyoruz.")
    html = signed_in.get(f"/paylasimlarim/{s.pk}/").content.decode()
    assert "Kantin işletmesiyle görüşüyoruz." in html
    assert "Birlik paylaşımını inceliyor." in html
    assert "Paylaşımı geri çek" not in html  # inceleme başladı


# ---------- fotoğraf ----------

@pytest.mark.django_db
def test_photo_upload_strips_location_and_is_private(signed_in, client, student, other):
    upload = SimpleUploadedFile("ogrenci_adi_soyadi.jpg", jpeg_with_gps(), content_type="image/jpeg")
    signed_in.post("/paylas/sorun/", {"topic": topic().pk, "title": "Kırık dolap", "body": "Spor salonunda.", "photo": upload})
    s = Submission.objects.get()
    assert s.photo
    assert "ogrenci_adi_soyadi" not in s.photo.name  # özgün dosya adı saklanmaz
    with s.photo.open("rb") as f:
        stored = Image.open(f)
        exif = stored.getexif()
        assert 0x8825 not in exif and 0x010F not in exif  # GPS ve cihaz bilgisi silindi

    response = signed_in.get(f"/paylasimlarim/{s.pk}/fotograf/")
    assert response.status_code == 200 and response["Content-Type"] == "image/jpeg"
    assert "private" in response["Cache-Control"]

    client.logout()
    client.force_login(other)
    assert client.get(f"/paylasimlarim/{s.pk}/fotograf/").status_code == 404
    client.logout()
    assert client.get(f"/paylasimlarim/{s.pk}/fotograf/").status_code == 302  # girişe yönlendirir


@pytest.mark.django_db
def test_large_photo_is_downscaled(signed_in):
    big = SimpleUploadedFile("buyuk.jpg", jpeg_with_gps((4000, 3000)), content_type="image/jpeg")
    signed_in.post("/paylas/sorun/", {"topic": topic().pk, "title": "Büyük", "body": "Fotoğraf", "photo": big})
    with Submission.objects.get().photo.open("rb") as f:
        assert max(Image.open(f).size) == 2400


@pytest.mark.django_db
@pytest.mark.parametrize("name,content", [
    ("belge.jpg", b"%PDF-1.4 bu bir fotograf degil"),
    ("hareketli.gif", None),
])
def test_rejects_non_photo_uploads(signed_in, name, content):
    if content is None:
        buf = io.BytesIO()
        Image.new("RGB", (10, 10)).save(buf, "GIF")
        content = buf.getvalue()
    upload = SimpleUploadedFile(name, content)
    response = signed_in.post("/paylas/sorun/", {"topic": topic().pk, "title": "T", "body": "B", "photo": upload})
    assert "photo" in response.context["form"].errors
    assert not Submission.objects.exists()


@pytest.mark.django_db
def test_rejects_photo_over_5mb(signed_in):
    upload = SimpleUploadedFile("koca.jpg", b"\xff\xd8" + b"0" * (5 * 1024 * 1024 + 10), content_type="image/jpeg")
    response = signed_in.post("/paylas/sorun/", {"topic": topic().pk, "title": "T", "body": "B", "photo": upload})
    assert "5 MB" in str(response.context["form"].errors["photo"])


@pytest.mark.django_db
def test_media_is_not_served_publicly(client, settings):
    assert client.get("/media/paylasimlar/x.jpg").status_code == 404


# ---------- ana sayfa ----------

@pytest.mark.django_db
def test_home_shows_counts_and_recent(signed_in, student):
    make(student, title="Açık olan")
    done = make(student, title="Biten")
    done.record(Status.DONE, "Oldu")
    html = signed_in.get("/").content.decode()
    assert "Açık olan" in html and "Biten" in html
    assert "Devam eden paylaşım" in html


@pytest.mark.django_db
def test_pages_in_english(signed_in, student):
    signed_in.post("/i18n/setlang/", {"language": "en", "next": "/"})
    s = make(student, kind=Kind.ISSUE, topic=topic(), title="Canteen")
    html = signed_in.get(f"/paylasimlarim/{s.pk}/").content.decode()
    assert "Your post reached the Union. They&#x27;ll send a first reply within 3 days." in html
    assert "Your post reached the Union." in html.split("Replies from the Union")[1]  # sistem notu da İngilizce
    assert "Cafeteria" in html  # konu adı İngilizce
    html = signed_in.get("/paylas/sorun/").content.decode()
    assert "Tips for a good post" in html
    assert "2 posts left today" in html  # bugün 1 paylaşım yapıldı, çoğul biçim


# ---------- silme ----------

@pytest.mark.django_db
def test_delete_own_submission_at_any_stage(signed_in, student):
    s = make(student)
    s.record(Status.IN_REVIEW, "Bakıyoruz.")
    s.student_reply("Ek bilgi")
    response = signed_in.post(f"/paylasimlarim/{s.pk}/sil/")
    assert response.status_code == 302 and response.url == "/paylasimlarim/"
    assert not Submission.objects.filter(pk=s.pk).exists()
    assert not SubmissionUpdate.objects.filter(submission_id=s.pk).exists()
    assert signed_in.get(f"/paylasimlarim/{s.pk}/").status_code == 404


@pytest.mark.django_db
def test_cannot_delete_someone_elses_submission(signed_in, other):
    s = make(other)
    assert signed_in.post(f"/paylasimlarim/{s.pk}/sil/").status_code == 404
    assert Submission.objects.filter(pk=s.pk).exists()


@pytest.mark.django_db
def test_cannot_delete_hidden_submission(signed_in, student):
    s = make(student, hidden_at=timezone.now(), hidden_reason="Hakaret")
    signed_in.post(f"/paylasimlarim/{s.pk}/sil/")
    assert Submission.objects.filter(pk=s.pk).exists()
    assert "Paylaşımı sil" not in signed_in.get(f"/paylasimlarim/{s.pk}/").content.decode()


@pytest.mark.django_db
def test_delete_requires_post(signed_in, student):
    s = make(student)
    assert signed_in.get(f"/paylasimlarim/{s.pk}/sil/").status_code == 405
    assert "Paylaşımı sil" in signed_in.get(f"/paylasimlarim/{s.pk}/").content.decode()


@pytest.mark.django_db
def test_deleted_submissions_still_count_towards_limit(signed_in, student, settings):
    settings.SUBMISSIONS_DAILY_LIMIT = 1
    s = make(student)
    signed_in.post(f"/paylasimlarim/{s.pk}/sil/")
    signed_in.post(f"/paylas/{Kind.OTHER}/", {"title": "Yeni", "body": "Açıklama"})
    assert Submission.objects.filter(author=student).count() == 0


@pytest.mark.django_db
def test_delete_removes_photo_file(signed_in, student, settings, tmp_path, django_capture_on_commit_callbacks):
    settings.MEDIA_ROOT = tmp_path
    upload = SimpleUploadedFile("foto.jpg", jpeg_with_gps(), content_type="image/jpeg")
    signed_in.post("/paylas/sorun/", {"topic": topic().pk, "title": "Foto", "body": "Açıklama", "photo": upload})
    s = Submission.objects.get(author=student)
    path = tmp_path / s.photo.name
    assert s.photo and path.is_file()
    with django_capture_on_commit_callbacks(execute=True):
        signed_in.post(f"/paylasimlarim/{s.pk}/sil/")
    assert not path.exists()
