from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.http import url_has_allowed_host_and_scheme


def home(request):
    """Giriş yapmamış ziyaretçiye açılış sayfası, öğrenciye kendi sayfası."""
    if request.user.is_authenticated:
        return render(request, "core/dashboard.html")
    return render(request, "core/landing.html")


def privacy(request):
    return render(request, "core/privacy.html")


def csrf_failure(request, reason=""):
    """Form güvenlik anahtarı geçersiz olduğunda gösterilen sayfa (CSRF_FAILURE_VIEW).

    Çoğunlukla sayfa uzun süre açık kaldığında ya da başka bir sekmede giriş
    yapıldığında olur. Öğrenciye teknik hata yerine ne yapacağını söyler.
    """
    back = request.META.get("HTTP_REFERER", "")
    if not url_has_allowed_host_and_scheme(back, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        back = "/"
    return render(request, "core/csrf_failure.html", {"back_url": back}, status=403)


def _database_ok():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            return cursor.fetchone() == (1,)
    except Exception:
        return False


def health(request):
    ok = _database_ok()
    return JsonResponse(
        {"durum": "ok" if ok else "hata", "veritabani": "ok" if ok else "ulasilamiyor"},
        status=200 if ok else 503,
    )
