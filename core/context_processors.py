from django.conf import settings

from accounts.models import Grade


def site(request):
    """Tüm şablonlarda kullanılan site bilgileri."""
    user = getattr(request, "user", None)
    union = bool(user and user.is_authenticated and user.is_union_member)
    if union:
        from submissions.models import Status, Submission

        union_new = Submission.objects.active().filter(status=Status.NEW).count()
    unread, grade_check = 0, False
    if user and user.is_authenticated:
        from django.utils import timezone

        from accounts.models import school_year_start
        from submissions.models import Submission

        unread = Submission.objects.unread_by_student(user).count()
        # Yeni öğretim yılında sınıf henüz onaylanmadıysa ana sayfada sorulur.
        confirmed = user.grade_confirmed_at
        grade_check = bool(user.grade) and (confirmed is None or confirmed < school_year_start(timezone.localdate()))
    return {
        "STUDENT_UNREAD": unread,
        "GRADE_CHECK": grade_check,
        "IS_UNION": union,
        "UNION_NEW_COUNT": union_new if union else 0,
        "SCHOOL_EMAIL_DOMAIN": settings.SCHOOL_EMAIL_DOMAIN,
        # Birliğin ilk yanıt için öğrencilere verdiği süre sözü (gün)
        "RESPONSE_DAYS": settings.UNION_RESPONSE_TARGET_DAYS,
        "GRADE_CHOICES": Grade.choices,
        # Geliştirmede e-postalar gönderilmez, sunucunun terminaline yazılır.
        "EMAILS_TO_CONSOLE": settings.EMAIL_BACKEND.endswith("console.EmailBackend"),
    }
