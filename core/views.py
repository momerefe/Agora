from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.http import url_has_allowed_host_and_scheme


def home(request):
    """Giriş yapmamış ziyaretçiye açılış sayfası, öğrenciye kendi ana sayfası."""
    if not request.user.is_authenticated:
        return render(request, "core/landing.html")

    from board.models import Announcement, Event
    from submissions.models import Submission
    from submissions.views import kind_cards, quota_context

    mine = list(Submission.objects.mine(request.user).select_related("topic").prefetch_related("updates"))
    return render(
        request,
        "core/home.html",
        {
            "recent": mine[:4],
            "open_count": sum(1 for s in mine if s.is_open),
            "closed_count": sum(1 for s in mine if not s.is_open),
            "total": len(mine),
            **quota_context(request.user),
            "kinds": kind_cards(),
            "announcements": Announcement.objects.for_user(request.user).current().select_related("event")[:3],
            "upcoming": Event.objects.upcoming()[:3],
        },
    )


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
