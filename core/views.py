from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render


def _database_ok():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            return cursor.fetchone() == (1,)
    except Exception:
        return False


def home(request):
    return render(request, "core/home.html", {"database_ok": _database_ok()})


def health(request):
    ok = _database_ok()
    return JsonResponse(
        {"durum": "ok" if ok else "hata", "veritabani": "ok" if ok else "ulasilamiyor"},
        status=200 if ok else 503,
    )
