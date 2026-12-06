"""Kayıt, e-posta doğrulama, giriş, çıkış ve şifre sıfırlama akışları."""
import re

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail

User = get_user_model()

SIGNUP = "/hesap/signup/"
LOGIN = "/hesap/login/"
LOGOUT = "/hesap/logout/"
RESET = "/hesap/password/reset/"
PASSWORD = "Kantin-Sirasi-2026"


def signup_data(**overrides):
    data = {
        "full_name": "Ayşe  Demir",
        "email": "Ayse.Demir@stu.koc.k12.tr",
        "grade": "11",
        "password1": PASSWORD,
        "password2": PASSWORD,
        "consent": "on",
    }
    data.update(overrides)
    return data


def link_from_last_mail(pattern):
    match = re.search(pattern, mail.outbox[-1].body)
    assert match, mail.outbox[-1].body
    return match.group(0)


def make_verified_user(email="deniz@stu.koc.k12.tr", password=PASSWORD):
    user = User.objects.create_user(email, password, full_name="Deniz Yılmaz", grade="10")
    EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
    return user


# ---------- kayıt ----------

@pytest.mark.django_db
def test_signup_creates_account_and_sends_verification(client):
    response = client.post(SIGNUP, signup_data())
    assert response.status_code == 302
    assert response["Location"] == "/hesap/confirm-email/"

    user = User.objects.get()
    assert user.email == "ayse.demir@stu.koc.k12.tr"
    assert user.full_name == "Ayşe Demir"  # fazla boşluk temizlendi
    assert user.grade == "11"
    assert user.privacy_consent_at is not None
    assert not EmailAddress.objects.get(user=user).verified

    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["ayse.demir@stu.koc.k12.tr"]
    assert mail.outbox[0].subject.startswith("[Voice of Students]")
    # Doğrulanmadan oturum açılmaz
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
@pytest.mark.parametrize("email", ["ayse@gmail.com", "ayse@koc.k12.tr", "ayse@stu.koc.k12.tr.evil.com"])
def test_signup_rejects_non_school_email(client, email):
    response = client.post(SIGNUP, signup_data(email=email))
    assert response.status_code == 200
    assert "stu.koc.k12.tr" in str(response.context["form"].errors["email"])
    assert not User.objects.exists()
    assert not mail.outbox


@pytest.mark.django_db
def test_signup_requires_consent_full_name_and_grade(client):
    response = client.post(SIGNUP, signup_data(consent="", full_name="Ayşe", grade=""))
    assert response.status_code == 200
    errors = response.context["form"].errors
    assert {"consent", "full_name", "grade"} <= set(errors)
    assert not User.objects.exists()


@pytest.mark.django_db
def test_signup_rejects_weak_or_mismatched_passwords(client):
    response = client.post(SIGNUP, signup_data(password1="12345678", password2="12345678"))
    assert "password1" in response.context["form"].errors
    response = client.post(SIGNUP, signup_data(password2="baska-bir-sifre-1"))
    assert "password2" in response.context["form"].errors
    assert not User.objects.exists()


@pytest.mark.django_db
def test_signup_with_existing_email_does_not_create_second_account(client):
    make_verified_user("ayse.demir@stu.koc.k12.tr")
    client.post(SIGNUP, signup_data())
    # Hesabın var olup olmadığı sızdırılmaz: aynı "e-postanı kontrol et" akışı
    # çalışır, yeni hesap açılmaz, adres sahibine bilgilendirme gider.
    assert User.objects.count() == 1
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["ayse.demir@stu.koc.k12.tr"]


@pytest.mark.django_db
def test_signup_page_errors_render_on_landing_with_register_tab(client):
    response = client.post(SIGNUP, signup_data(email="ayse@gmail.com"))
    html = response.content.decode()
    assert 'id="tab-register" aria-controls="f-register" aria-selected="true"' in html
    assert 'data-focus="1"' in html
    assert 'value="Ayşe  Demir"' in html  # girilen değer korunur
    assert 'name="password1"' in html and PASSWORD not in html  # şifre geri yazılmaz


# ---------- doğrulama ve giriş ----------

@pytest.mark.django_db
def test_email_confirmation_activates_and_logs_in(client):
    client.post(SIGNUP, signup_data())
    confirm_url = link_from_last_mail(r"https?://[^/\s]+(/hesap/confirm-email/[^/\s]+/)").split("testserver")[-1]
    response = client.get(confirm_url)
    assert response.status_code == 200
    response = client.post(confirm_url)
    assert response.status_code == 302

    assert EmailAddress.objects.get().verified
    assert "_auth_user_id" in client.session
    home = client.get("/")
    assert "Merhaba Ayşe" in home.content.decode()
    assert "11. sınıf" in home.content.decode()


@pytest.mark.django_db
def test_unverified_account_cannot_log_in(client):
    client.post(SIGNUP, signup_data())
    mail.outbox.clear()
    response = client.post(LOGIN, {"login": "ayse.demir@stu.koc.k12.tr", "password": PASSWORD})
    assert response.status_code == 302
    assert response["Location"] == "/hesap/confirm-email/"
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
def test_login_with_verified_account(client):
    make_verified_user()
    response = client.post(LOGIN, {"login": "DENIZ@stu.koc.k12.tr", "password": PASSWORD, "remember": "on"})
    assert response.status_code == 302
    assert response["Location"] == "/"
    assert "_auth_user_id" in client.session
    assert "Merhaba Deniz" in client.get("/").content.decode()


@pytest.mark.django_db
def test_login_without_remember_ends_with_browser(client):
    make_verified_user()
    client.post(LOGIN, {"login": "deniz@stu.koc.k12.tr", "password": PASSWORD})
    assert client.session.get_expire_at_browser_close()


@pytest.mark.django_db
def test_wrong_password_shows_error_on_landing(client):
    make_verified_user()
    response = client.post(LOGIN, {"login": "deniz@stu.koc.k12.tr", "password": "yanlis-sifre-1"})
    assert response.status_code == 200
    assert "_auth_user_id" not in client.session
    html = response.content.decode()
    assert 'class="alert show bad"' in html
    assert 'value="deniz@stu.koc.k12.tr"' in html


@pytest.mark.django_db
def test_repeated_failed_logins_are_rate_limited(client):
    make_verified_user()
    for _ in range(5):
        client.post(LOGIN, {"login": "deniz@stu.koc.k12.tr", "password": "yanlis-sifre-1"})
    # Doğru şifre bile bir süre kabul edilmez
    response = client.post(LOGIN, {"login": "deniz@stu.koc.k12.tr", "password": PASSWORD})
    assert "_auth_user_id" not in client.session
    assert response.status_code in (200, 429)


@pytest.mark.django_db
def test_logout_requires_post(client):
    user = make_verified_user()
    client.force_login(user)
    client.get(LOGOUT)
    assert "_auth_user_id" in client.session  # GET ile çıkış yapılmaz
    client.post(LOGOUT)
    assert "_auth_user_id" not in client.session


# ---------- şifre sıfırlama ----------

@pytest.mark.django_db
def test_password_reset_flow(client):
    make_verified_user()
    response = client.post(RESET, {"email": "deniz@stu.koc.k12.tr"})
    assert response.status_code == 302
    assert len(mail.outbox) == 1

    key_url = link_from_last_mail(r"/hesap/password/reset/key/[^\s]+/")
    response = client.get(key_url, follow=True)  # allauth anahtarı oturuma alıp yönlendirir
    form_url = response.redirect_chain[-1][0] if response.redirect_chain else key_url
    response = client.post(form_url, {"password1": "Yeni-Sifre-2027", "password2": "Yeni-Sifre-2027"})
    assert response.status_code == 302

    client.logout()
    client.post(LOGIN, {"login": "deniz@stu.koc.k12.tr", "password": "Yeni-Sifre-2027"})
    assert "_auth_user_id" in client.session


@pytest.mark.django_db
def test_password_reset_for_unknown_email_reveals_nothing(client):
    response = client.post(RESET, {"email": "kimse@stu.koc.k12.tr"})
    assert response.status_code == 302  # var olan hesapla aynı yanıt


# ---------- roller ----------

@pytest.mark.django_db
def test_union_groups_exist_and_grant_role():
    user = make_verified_user()
    assert not user.is_union_member
    user.groups.add(Group.objects.get(name="Birlik üyesi"))
    assert user.is_union_member
    assert Group.objects.filter(name="Birlik yöneticisi").exists()


# ---------- yönetim panelinde e-posta değişikliği ----------

@pytest.mark.django_db
def test_changing_email_in_admin_frees_old_address(client):
    admin = User.objects.create_superuser("ayse.demir@stu.koc.k12.tr", PASSWORD, full_name="Ayşe Demir")
    # Yönetici bir ara sitenin giriş formunu kullanmış: okul adresi için e-posta kaydı oluşmuş
    EmailAddress.objects.create(user=admin, email="ayse.demir@stu.koc.k12.tr", primary=True, verified=False)
    client.force_login(admin)
    url = f"/yonetim/accounts/user/{admin.pk}/change/"
    form = client.get(url).context["adminform"].form
    data = {k: v for k, v in form.initial.items() if v is not None and k not in ("password", "groups", "user_permissions", "last_login", "date_joined", "privacy_consent_at")}
    data.update({"email": "ayse.kisisel@example.com", "full_name": "Ayşe Demir", "is_active": "on", "is_staff": "on", "is_superuser": "on"})
    response = client.post(url, data)
    assert response.status_code == 302, response.context["adminform"].form.errors if response.context else ""
    assert not EmailAddress.objects.filter(email__iexact="ayse.demir@stu.koc.k12.tr").exists()

    # Okul adresi artık boşta: onunla öğrenci hesabı açılabilir
    client.logout()
    client.post(SIGNUP, signup_data())
    assert User.objects.filter(email="ayse.demir@stu.koc.k12.tr", is_superuser=False).exists()
