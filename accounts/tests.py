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
