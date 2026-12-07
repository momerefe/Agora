"""Duyuru ve takvimi denemek için örnek içerik ekler ya da siler.

    .venv/bin/python manage.py ornek_pano          # ekler (bugüne göre tarihli)
    .venv/bin/python manage.py ornek_pano --sil    # yalnızca bu komutun eklediklerini siler

Örnekler demoda gerçek gibi görünsün diye başlıklarda işaret yoktur. Komut kendi
eklediklerini başlığından ve kimsenin eklemediğinden (created_by boş) tanır; Birliğin
panelden aynı adla eklediği bir duyuruya dokunmaz.
"""
from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from board.models import Announcement, Event

LEGACY_MARK = "[örnek]"  # eski sürümün başlık ön eki; yalnızca temizlik için
LEGACY_TITLES = ["Voice of Students açıldı"]  # site adı değişmeden önceki örnek başlıklar


def at(days, hour, minute=0):
    d = timezone.localdate() + timedelta(days=days)
    return timezone.make_aware(datetime.combine(d, time(hour, minute)))


EVENTS = [
    ("Birlik açık oturumu", 3, (15, 45), (16, 45), "Konferans salonu", "Öğrenci Birliği bu dönem gelen paylaşımları ve yapılanları anlatıyor. Soru sormak isteyen herkes gelebilir."),
    ("Sınav haftası öncesi kahvaltı", 8, (8, 0), (8, 45), "Yemekhane", "Final haftası başlamadan önce tüm lise için kahvaltı."),
    ("Yılbaşı pazarı", 12, (12, 30), (16, 0), "Avlu", "Kulüplerin ve öğrenci gruplarının stantları. Gelir Birliğin yardım kampanyasına aktarılacak."),
    ("Münazara turnuvası finali", 20, (14, 0), (16, 30), "Konferans salonu", "Sınıflar arası münazara turnuvasının finali. İzleyici olarak herkes davetli."),
    ("Kulüpler fuarı", -10, (12, 30), (15, 0), "Spor salonu", "Tüm kulüplerin tanıtım stantları."),
    ("Birlik seçimleri bilgilendirmesi", 34, (15, 45), (16, 30), "Konferans salonu", "Bahar dönemi Birlik seçimlerine aday olmak isteyenler için bilgilendirme."),
]

ANNOUNCEMENTS = [
    ("Agora açıldı", "Artık sorunlarını, etkinlik ve sponsorluk önerilerini buradan doğrudan Öğrenci Birliğine iletebilirsin. Her paylaşımı okuyoruz ve her birine yanıt veriyoruz.", -2, True, False, None),
    ("Yılbaşı pazarı için stant başvuruları açık", "Stant açmak isteyen kulüpler ve öğrenci grupları bu Cuma gününe kadar Birlik üyelerinden birine haber verebilir.", -1, False, False, "Yılbaşı pazarı"),
    ("Birlik açık oturumu bu hafta", "Gelen paylaşımlar ve bu dönem yapılanlar hakkında konuşacağız. Sorularını getir.", -3, False, False, "Birlik açık oturumu"),
    ("Kantin sırası hakkında", "Öğle arası kantin sırasıyla ilgili çok sayıda paylaşım aldık. Kantin işletmesiyle görüşme talep ettik; sonucu buradan duyuracağız.", -4, False, False, None),
    ("Kulüpler fuarına katılan herkese teşekkürler", "Fuar boyunca 30'dan fazla kulüp stant açtı. Emeği geçen herkese teşekkür ederiz.", -9, False, True, "Kulüpler fuarı"),
]


class Command(BaseCommand):
    help = "Duyuru ve takvim için örnek içerik ekler (--sil ile kaldırır)."

    def add_arguments(self, parser):
        parser.add_argument("--sil", action="store_true", help="Bu komutun eklediği örnekleri sil.")

    def handle(self, *args, sil=False, **options):
        self.remove()
        if sil:
            self.stdout.write(self.style.SUCCESS("Örnek duyuru ve etkinlikler silindi."))
            return

        events = {}
        for title, day, start, end, place, desc in EVENTS:
            events[title] = Event.objects.create(
                title=title, starts_at=at(day, *start), ends_at=at(day, *end), location=place, description=desc
            )
        for title, body, day, pinned, archived, event_title in ANNOUNCEMENTS:
            Announcement.objects.create(
                title=title, body=body, publish_at=at(day, 9), is_pinned=pinned, is_archived=archived,
                event=events.get(event_title),
            )
        self.stdout.write(self.style.SUCCESS(f"{len(EVENTS)} etkinlik ve {len(ANNOUNCEMENTS)} duyuru eklendi."))

    def remove(self):
        mine = dict(created_by__isnull=True)
        Announcement.objects.filter(title__in=[a[0] for a in ANNOUNCEMENTS], **mine).delete()
        Event.objects.filter(title__in=[e[0] for e in EVENTS], **mine).delete()
        Announcement.objects.filter(title__startswith=LEGACY_MARK).delete()
        Announcement.objects.filter(title__in=LEGACY_TITLES, created_by__isnull=True).delete()
        Event.objects.filter(title__startswith=LEGACY_MARK).delete()
