"""Yanıt süresi hatırlatması: her gün bir kez çalıştırılır (ör. cron ile sabah 8'de).

    .venv/bin/python manage.py hatirlat

Birliğin yanıt sözü (UNION_RESPONSE_TARGET_DAYS) dolmak üzere ya da dolmuş olan
paylaşımlar, üstlenen üyeye; kimse üstlenmediyse tüm Birlik üyelerine tek bir
özet e-postayla bildirilir. Aynı paylaşım için günde en fazla bir hatırlatma gider.
"""
from collections import defaultdict
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone, translation

from accounts.models import UNION_ADMIN_GROUP, UNION_MEMBER_GROUP, User
from union.views import _waiting_days, waiting_qs


class Command(BaseCommand):
    help = "Yanıt süresi dolmak üzere olan paylaşımları Birlik üyelerine e-postayla hatırlatır."

    def add_arguments(self, parser):
        parser.add_argument("--deneme", action="store_true", help="E-posta göndermeden kimlere gideceğini yazar.")

    def handle(self, *args, deneme=False, **options):
        target = settings.UNION_RESPONSE_TARGET_DAYS
        now = timezone.now()
        due = [
            s for s in waiting_qs().select_related("assignee")
            if _waiting_days(s) >= target - 1 and (s.reminder_sent_at is None or s.reminder_sent_at < now - timedelta(hours=20))
        ]
        if not due:
            self.stdout.write("Hatırlatılacak paylaşım yok.")
            return

        members = list(
            User.objects.filter(groups__name__in=[UNION_MEMBER_GROUP, UNION_ADMIN_GROUP], is_active=True).distinct()
        )
        per_member = defaultdict(list)
        for s in due:
            for m in ([s.assignee] if s.assignee and s.assignee.is_active else members):
                per_member[m].append(s)

        base = settings.SITE_URL.rstrip("/")
        sent = 0
        for member, items in per_member.items():
            rows = [{
                "s": s, "days": _waiting_days(s), "late": _waiting_days(s) >= target,
                "url": base + reverse("union:detail", args=[s.pk]),
            } for s in sorted(items, key=lambda s: -_waiting_days(s))]
            with translation.override("tr"):
                ctx = {"member": member, "rows": rows, "target": target, "inbox": base + reverse("union:inbox")}
                subject = render_to_string("union/email/reminder_subject.txt", ctx).strip()
                body = render_to_string("union/email/reminder_message.txt", ctx)
            if deneme:
                self.stdout.write(f"{member.email}: {len(rows)} paylaşım")
                continue
            send_mail(settings.ACCOUNT_EMAIL_SUBJECT_PREFIX + subject, body, settings.DEFAULT_FROM_EMAIL, [member.email])
            sent += 1
        if not deneme:
            type(due[0]).objects.filter(pk__in=[s.pk for s in due]).update(reminder_sent_at=now)
        self.stdout.write(f"{len(due)} paylaşım için {sent} üyeye hatırlatma gönderildi.")
