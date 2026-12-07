import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

User = get_user_model()


@pytest.mark.django_db
def test_create_user_uses_email_and_lowercases_it():
    user = User.objects.create_user("Ayse.Demir@STU.koc.k12.tr", "guclu-sifre-1", full_name="Ayşe Demir", grade="11")
    assert user.email == "ayse.demir@stu.koc.k12.tr"
    assert user.check_password("guclu-sifre-1")
    assert not user.is_staff and not user.is_superuser
    assert user.get_short_name() == "Ayşe"
    assert user.get_grade_display() == "11. sınıf"


@pytest.mark.django_db
def test_create_user_requires_email():
    with pytest.raises(ValueError):
        User.objects.create_user("", "guclu-sifre-1", full_name="İsimsiz")


@pytest.mark.django_db
def test_email_is_unique_regardless_of_case():
    User.objects.create_user("deniz@stu.koc.k12.tr", "guclu-sifre-1", full_name="Deniz")
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user("DENIZ@stu.koc.k12.tr", "guclu-sifre-2", full_name="Deniz 2")


@pytest.mark.django_db
def test_create_superuser_sets_flags():
    admin = User.objects.create_superuser("yonetici@example.com", "guclu-sifre-1", full_name="Site Yöneticisi")
    assert admin.is_staff and admin.is_superuser


@pytest.mark.django_db
def test_admin_requires_login(client):
    response = client.get("/yonetim/")
    assert response.status_code == 302
    assert "/yonetim/login/" in response["Location"]


# ---------- Hesabım ve yeni dönem sınıf onayı ----------

from datetime import date  # noqa: E402

import pytest as _pytest  # noqa: E402
from django.contrib.auth import get_user_model as _gum  # noqa: E402

from accounts.models import school_year_start  # noqa: E402


def test_school_year_start():
    assert school_year_start(date(2026, 12, 7)) == date(2026, 9, 1)
    assert school_year_start(date(2027, 3, 1)) == date(2026, 9, 1)
    assert school_year_start(date(2027, 9, 1)) == date(2027, 9, 1)


@_pytest.mark.django_db
def test_profile_updates_name_and_grade(client):
    u = _gum().objects.create_user("ada@stu.koc.k12.tr", "Kantin-Sirasi-2026", full_name="Ada Yıldız", grade="10")
    client.force_login(u)
    assert client.get("/hesabim/").status_code == 200
    r = client.post("/hesabim/", {"full_name": "Ada", "grade": "11"})
    assert r.status_code == 200 and "Adını ve soyadını yaz." in r.content.decode()
    client.post("/hesabim/", {"full_name": "Ada  Nur Yıldız", "grade": "11"})
    u.refresh_from_db()
    assert u.full_name == "Ada Nur Yıldız" and u.grade == "11" and u.grade_confirmed_at is not None
    assert client.post("/hesabim/", {"full_name": "Ada Yıldız", "grade": "", "email": "x@y.com"}).status_code == 200
    u.refresh_from_db()
    assert u.email == "ada@stu.koc.k12.tr"


@_pytest.mark.django_db
def test_grade_check_banner_in_new_school_year(client):
    u = _gum().objects.create_user("ada@stu.koc.k12.tr", "Kantin-Sirasi-2026", full_name="Ada Yıldız", grade="10")
    u.grade_confirmed_at = date(2020, 10, 1)
    u.save()
    client.force_login(u)
    assert "Yeni dönem başladı" in client.get("/").content.decode()
    r = client.post("/hesabim/sinif-onay/", {"next": "https://kotu.example.com/"})
    assert r.url == "/"  # dış adrese yönlendirmez
    assert "Yeni dönem başladı" not in client.get("/").content.decode()


@_pytest.mark.django_db
def test_password_change_page_uses_site_layout(client):
    u = _gum().objects.create_user("ada@stu.koc.k12.tr", "Kantin-Sirasi-2026", full_name="Ada Yıldız", grade="10")
    client.force_login(u)
    page = client.get("/hesap/password/change/").content.decode()
    assert "Şifreyi değiştir" in page and 'name="oldpassword"' in page
    r = client.post("/hesap/password/change/", {
        "oldpassword": "Kantin-Sirasi-2026", "password1": "Yeni-Sifre-Kantin-27", "password2": "Yeni-Sifre-Kantin-27",
    })
    assert r.status_code == 302 and r.url == "/hesabim/"
