"""Yayın zamanı gelmiş özel duyuruların e-postalarını gönderir.

Hemen yayımlanan özel duyurular kaydedilirken gönderilir; bu komut ileri tarihe
planlananlar içindir. Yayında birkaç dakikada bir çalışacak şekilde zamanlanır:

    */10 * * * * cd /yol/VoiceofStudents && .venv/bin/python manage.py duyuru_bildir
"""
from django.core.management.base import BaseCommand

from union.notify import due_private_announcements


class Command(BaseCommand):
    help = "Yayın zamanı gelmiş özel duyuruların e-postalarını gönderir."

    def handle(self, *args, **options):
        sent = due_private_announcements()
        self.stdout.write(f"{sent} e-posta gönderildi.")
