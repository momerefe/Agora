"""Öğrenciye giden durum e-postaları. Karar gereği her zaman Türkçe gider."""
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation


def status_changed(request, submission, update, changed=True):
    """changed=False: durum aynı kaldı, yalnızca not eklendi."""
    with translation.override("tr"):
        context = {
            "submission": submission,
            "update": update,
            "changed": changed,
            "url": request.build_absolute_uri(reverse("submissions:detail", args=[submission.pk])),
        }
        subject = render_to_string("union/email/status_subject.txt", context).strip()
        body = render_to_string("union/email/status_message.txt", context)
    send_mail(
        settings.ACCOUNT_EMAIL_SUBJECT_PREFIX + subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [submission.author.email],
        fail_silently=False,
    )


def restricted(request, restriction):
    """Öğrenciye paylaşım kısıtlaması bildirimi (Türkçe)."""
    with translation.override("tr"):
        context = {"r": restriction, "url": request.build_absolute_uri(reverse("submissions:choose"))}
        subject = render_to_string("union/email/restriction_subject.txt", context).strip()
        body = render_to_string("union/email/restriction_message.txt", context)
    send_mail(
        settings.ACCOUNT_EMAIL_SUBJECT_PREFIX + subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [restriction.user.email],
        fail_silently=False,
    )


def private_announcement(announcement):
    """Yayındaki özel duyuruyu henüz e-posta almamış alıcılara gönderir (Türkçe).

    Her öğrenciye ayrı e-posta gider; alıcılar birbirini görmez. Gönderilen sayısını döndürür.
    """
    from board.models import AnnouncementRecipient

    a = announcement
    if not (a.is_private and a.notify_by_email and a.is_published and not a.is_archived):
        return 0
    pending = AnnouncementRecipient.objects.filter(announcement=a, emailed_at__isnull=True).select_related("user")
    url = settings.SITE_URL.rstrip("/") + reverse("board:announcements") + f"#duyuru-{a.pk}"
    sent = 0
    for delivery in pending:
        with translation.override("tr"):
            context = {"a": a, "user": delivery.user, "url": url}
            subject = render_to_string("union/email/private_announcement_subject.txt", context).strip()
            body = render_to_string("union/email/private_announcement_message.txt", context)
        send_mail(settings.ACCOUNT_EMAIL_SUBJECT_PREFIX + subject, body, settings.DEFAULT_FROM_EMAIL, [delivery.user.email])
        AnnouncementRecipient.objects.filter(pk=delivery.pk).update(emailed_at=timezone.now())
        sent += 1
    return sent


def due_private_announcements():
    """Yayın zamanı gelmiş, e-postası bekleyen özel duyurular (planlı duyurular için)."""
    from board.models import Announcement

    due = Announcement.objects.published().filter(
        is_private=True, notify_by_email=True, is_archived=False, deliveries__emailed_at__isnull=True
    ).distinct()
    return sum(private_announcement(a) for a in due)
