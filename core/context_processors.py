from django.conf import settings

from accounts.models import Grade


def site(request):
    """Tüm şablonlarda kullanılan site bilgileri."""
    return {
        "SCHOOL_EMAIL_DOMAIN": settings.SCHOOL_EMAIL_DOMAIN,
        "GRADE_CHOICES": Grade.choices,
        # Geliştirmede e-postalar gönderilmez, sunucunun terminaline yazılır.
        "EMAILS_TO_CONSOLE": settings.EMAIL_BACKEND.endswith("console.EmailBackend"),
    }
