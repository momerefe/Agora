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


# ---------- hata sayfaları ----------

from django.contrib.auth.models import AnonymousUser  # noqa: E402
from django.core.exceptions import PermissionDenied  # noqa: E402
from django.test import RequestFactory  # noqa: E402
from django.utils import translation  # noqa: E402
from django.views import defaults  # noqa: E402


@pytest.mark.django_db
def test_404_page_is_friendly_and_does_not_leak_urls(client, settings):
    settings.DEBUG = False
    r = client.get("/olmayan-sayfa/")
    assert r.status_code == 404
    html = r.content.decode()
    assert "Bu sayfayı bulamadık" in html and "Ana sayfaya dön" in html
    assert "URLconf" not in html and "yonetim/" not in html  # adres listesi görünmez
    assert "Şunlar işine yarayabilir" not in html  # girişsiz ziyaretçiye menü bağlantısı yok

    user = get_user_model().objects.create_user("deniz@stu.koc.k12.tr", "Gecerli-Sifre-2026", full_name="Deniz Yılmaz", grade="10")
    client.force_login(user)
    html = client.get("/paylasimlarim/999999/").content.decode()
    assert "Bu sayfayı bulamadık" in html and "Şunlar işine yarayabilir" in html and "Deniz" in html


@pytest.mark.django_db
def test_404_page_in_english(client, settings):
    settings.DEBUG = False
    client.cookies["django_language"] = "en"
    html = client.get("/olmayan-sayfa/").content.decode()
    assert "We couldn't find this page" in html and "Back to home" in html


@pytest.mark.django_db
def test_403_and_400_pages():
    request = RequestFactory().get("/")
    request.user = AnonymousUser()
    with translation.override("tr"):
        r = defaults.permission_denied(request, PermissionDenied())
        assert r.status_code == 403 and "Bu sayfayı açma iznin yok" in r.content.decode()
        r = defaults.bad_request(request, Exception())
        assert r.status_code == 400 and "Bir şeyler ters gitti" in r.content.decode()


def test_500_page_renders_without_database_or_user():
    # Veritabanı işaretlenmeden (django_db yok) çizilebilmeli: çöküşte de açılır.
    request = RequestFactory().get("/")
    with translation.override("tr"):
        r = defaults.server_error(request)
    html = r.content.decode()
    assert r.status_code == 500
    assert "Bizden kaynaklı bir sorun oluştu" in html and "Yeniden dene" in html
    assert "css/site.css" in html
