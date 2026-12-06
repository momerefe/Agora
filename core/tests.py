import pytest
from django.contrib.auth import get_user_model


@pytest.mark.django_db
def test_landing_page_for_visitors(client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.content.decode()
    assert "Sesin okulda <em>duyulsun.</em>" in html
    assert 'action="/hesap/login/"' in html
    assert 'action="/hesap/signup/"' in html
    assert "11. sınıf" in html  # sınıf seçenekleri
    assert 'data-focus="1"' not in html  # açılışta forma atlamaz
    assert "js/landing.js" in html


@pytest.mark.django_db
def test_login_page_is_landing_with_login_tab_focused(client):
    html = client.get("/hesap/login/").content.decode()
    assert 'id="tab-login" aria-controls="f-login" aria-selected="true"' in html
    assert 'data-focus="1"' in html


@pytest.mark.django_db
def test_dashboard_for_signed_in_student(client):
    user = get_user_model().objects.create_user("deniz@stu.koc.k12.tr", "x-guclu-sifre-1", full_name="Deniz Yılmaz", grade="10")
    client.force_login(user)
    html = client.get("/").content.decode()
    assert "Merhaba Deniz" in html
    assert "deniz@stu.koc.k12.tr" in html
    assert 'action="/hesap/logout/"' in html


@pytest.mark.django_db
def test_privacy_page(client):
    response = client.get("/aydinlatma/")
    assert response.status_code == 200
    assert "Hangi bilgileri topluyoruz?" in response.content.decode()


@pytest.mark.django_db
def test_health_reports_database(client):
    response = client.get("/saglik/")
    assert response.status_code == 200
    assert response.json() == {"durum": "ok", "veritabani": "ok"}


@pytest.mark.django_db
def test_language_switch_to_english(client):
    response = client.post("/i18n/setlang/", {"language": "en", "next": "/"})
    assert response.status_code == 302
    html = client.get("/").content.decode()
    assert '<html lang="en">' in html
    assert "Make your voice <em>heard.</em>" in html
    assert "Create account" in html


@pytest.mark.django_db
def test_signup_error_in_english(client):
    client.post("/i18n/setlang/", {"language": "en", "next": "/"})
    response = client.post("/hesap/signup/", {"full_name": "Ayse Demir", "email": "ayse@gmail.com", "grade": "11",
                                              "password1": "Kantin-Sirasi-2026", "password2": "Kantin-Sirasi-2026", "consent": "on"})
    assert "You can only sign up with a school email ending in @stu.koc.k12.tr." in response.content.decode()


@pytest.mark.django_db
def test_expired_form_shows_friendly_page():
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    client.get("/hesap/signup/")
    response = client.post("/hesap/signup/", {"email": "ayse@stu.koc.k12.tr", "csrfmiddlewaretoken": "eski-anahtar"},
                           HTTP_REFERER="http://testserver/hesap/signup/")
    assert response.status_code == 403
    html = response.content.decode()
    assert "Sayfanın süresi doldu" in html
    assert 'href="http://testserver/hesap/signup/"' in html


@pytest.mark.django_db
def test_expired_form_page_ignores_foreign_referer():
    from django.test import Client

    client = Client(enforce_csrf_checks=True)
    response = client.post("/hesap/login/", {}, HTTP_REFERER="https://kotu-site.example/")
    assert response.status_code == 403
    assert 'href="/"' in response.content.decode()


@pytest.mark.django_db
def test_logout_notice_can_be_dismissed(client):
    user = get_user_model().objects.create_user("deniz@stu.koc.k12.tr", "x-guclu-sifre-1", full_name="Deniz Yılmaz")
    client.force_login(user)
    html = client.post("/hesap/logout/", follow=True).content.decode()
    assert '<div class="flash"' in html and 'class="flash-x"' in html
    # Bildirim bir kez gösterilir; sayfa yenilenince yoktur
    assert 'class="flash-x"' not in client.get("/").content.decode()


@pytest.mark.django_db
def test_static_assets_are_versioned(client):
    """Stil ve betik adresleri dosya değişince değişir; tarayıcı eski kopyayı kullanmaz."""
    import re
    html = client.get("/").content.decode()
    assert re.search(r"/static/js/landing\.js\?v=\d+", html)
    assert re.search(r"/static/css/landing\.css\?v=\d+", html)
