from django.conf import settings

from accounts.models import Grade


def site(request):
    """Tüm şablonlarda kullanılan site bilgileri."""
    user = getattr(request, "user", None)
    union = bool(user and user.is_authenticated and user.is_union_member)
    if union:
        from submissions.models import Status, Submission

        union_new = Submission.objects.filter(status=Status.NEW).count()
    return {
        "IS_UNION": union,
        "UNION_NEW_COUNT": union_new if union else 0,
        "SCHOOL_EMAIL_DOMAIN": settings.SCHOOL_EMAIL_DOMAIN,
        "GRADE_CHOICES": Grade.choices,
        # Geliştirmede e-postalar gönderilmez, sunucunun terminaline yazılır.
        "EMAILS_TO_CONSOLE": settings.EMAIL_BACKEND.endswith("console.EmailBackend"),
    }
