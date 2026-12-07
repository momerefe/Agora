"""Öğrenciye giden durum e-postaları. Karar gereği her zaman Türkçe gider."""
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import translation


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
