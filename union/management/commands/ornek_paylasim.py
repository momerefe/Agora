"""Paylaşım akışını denemek için örnek hesaplar ve paylaşımlar ekler ya da siler.

    .venv/bin/python manage.py ornek_paylasim          # ekler (bugüne göre tarihli)
    .venv/bin/python manage.py ornek_paylasim --sil    # yalnızca bu komutun eklediklerini siler

Örnek hesapların hepsi "ornek." ile başlayan okul adresleridir ve aynı şifreyi kullanır.
Var olan hesaplara dokunmaz.
"""
from datetime import date, timedelta

from allauth.account.models import EmailAddress
from django.contrib.auth.models import Group
from django.contrib.sessions.models import Session
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import UNION_MEMBER_GROUP, User
from board.models import Announcement, AnnouncementRecipient
from submissions.models import Feedback, Kind, Status, Submission, SubmissionUpdate, Topic
from union.models import AuditEntry, InternalNote

PREFIX = "ornek."
DOMAIN = "@stu.koc.k12.tr"
PASSWORD = "Ornek-Deneme-2026"

USERS = {
    # anahtar: (ad soyad, sınıf, Birlik üyesi mi)
    "ece": ("Ece Kara", "11", True),
    "can": ("Can Bulut", "12", True),
    "deniz": ("Deniz Yılmaz", "10", False),
    "zeynep": ("Zeynep Aydın", "hazirlik", False),
    "mert": ("Mert Şahin", "12", False),
    "ayse": ("Ayşe Demir", "11", False),
}

# Her paylaşım: (gönderen, tür, konu, başlık, metin, gizli mi, kaç saat önce, adımlar, ek alanlar)
# Adım: (kaç saat önce, kim, ne, durum/değer, not)
#   kim: Birlik üyesinin anahtarı ya da "ogrenci"
#   ne:  "durum" (Birlik yanıtı), "yanit" (öğrencinin yanıtı), "ic" (iç not),
#        "ustlen" (yalnızca üstlenme), "degerlendir" (öğrencinin değerlendirmesi)
SUBMISSIONS = [
    ("mert", Kind.ISSUE, "Yemekhane", "Yemekhanede sıra çok uzun",
     "Öğle arasında yemekhane sırası 25 dakikayı buluyor; yemeğe vakit kalmıyor. Özellikle 12.30'da iki kat aynı anda iniyor.",
     True, 4 * 24 + 3, [], {}),
    ("zeynep", Kind.ISSUE, "Tesis", "Hazırlık katında priz yok",
     "Hazırlık sınıflarında arka sıralarda hiç priz yok, tablet ve bilgisayarlar gün ortasında kapanıyor.",
     False, 2 * 24 + 2, [], {}),
    ("ayse", Kind.SPONSOR, None, "Kahve dükkânı sponsorluğu",
     "Okulun yakınındaki kahve dükkânı yılbaşı pazarına sponsor olmak istiyor. Sahibiyle konuştum, Birlikle görüşmeye açık.",
     False, 5, [], {"sponsor_business": "Köşe Kahve", "sponsor_reason": "Öğrencilerin sık gittiği bir yer, pazara ikram ve hediye çeki verebilir."}),
    ("ayse", Kind.EVENT, None, "Sınıflar arası voleybol turnuvası",
     "Bahar döneminde öğle aralarında sınıflar arası voleybol turnuvası yapılabilir. Hakemlik için spor kulübüyle konuştum.",
     False, 26, [], {"event_when": "Mart–Nisan, öğle araları", "event_audience": "tum", "event_wants_to_help": True}),
    ("deniz", Kind.ISSUE, "Servis", "Servis sabah çok erken geliyor",
     "Kadıköy servisi son iki haftadır durağa 6.40'ta geliyor, eskiden 7.00'ydi. Kimseye haber verilmedi.",
     False, 3 * 24 + 5, [
         (3 * 24, "ece", "durum", Status.IN_REVIEW, "Merhaba, haber verdiğin için teşekkürler. Hangi durak ve hangi servis numarası olduğunu yazabilir misin? Servis firmasına iletirken gerekecek."),
         (50, "ogrenci", "yanit", None, "Kadıköy 4 numaralı servis, Moda durağı. Bizim duraktan 6 kişi biniyoruz."),
         (49, "ece", "ic", None, "Servis koordinatörüne yazdım, cevap bekliyorum. Dönünce öğrenciye yazarım."),
         (6, "ogrenci", "yanit", None, "Bu sabah da 6.40'ta geldi. Bir gelişme var mı?"),
     ], {}),
    ("deniz", Kind.ISSUE, "Kulüpler", "Kulüp odası anahtarı",
     "Robotik kulübü odasının anahtarı sadece bir öğretmende; o yokken odaya giremiyoruz, malzemeler içeride kalıyor.",
     True, 2 * 24, [
         (30, "can", "durum", Status.FORWARDED, "Konuyu kulüplerden sorumlu müdür yardımcısına ilettik. Kulüp başkanına ikinci bir anahtar verilmesini önerdik; yanıt gelince buradan yazacağız."),
         (29, "can", "ic", None, "Müdür yardımcısı perşembe günü toplantıda konuşacağını söyledi."),
         (20, "ece", "ic", None, "Satranç kulübünde de aynı sorun var, ikisini birlikte götürelim."),
     ], {}),
    ("deniz", Kind.ISSUE, "Tesis", "Kütüphanede ısıtma çalışmıyor",
     "Kütüphanenin üst katı çok soğuk, montla oturuyoruz.",
     False, 6 * 24, [
         (5 * 24, "ece", "durum", Status.IN_REVIEW, "Teknik servise bildirdik."),
         (3, "ece", "durum", Status.DONE, "Teknik servis üst kattaki iki radyatörü değiştirdi; bugünden itibaren ısıtma çalışıyor. Hâlâ soğuksa buradan yaz."),
     ], {}),
    ("zeynep", Kind.OTHER, None, "Hazırlık öğrencileri Birliğe nasıl katılabilir?",
     "Hazırlık öğrencileri Birlik seçimlerine aday olabiliyor mu?",
     False, 9 * 24, [
         (8 * 24, "can", "durum", Status.ANSWERED, "Evet, hazırlık öğrencileri de aday olabiliyor. Bahar dönemindeki seçim bilgilendirmesinde ayrıntıları anlatacağız; takvimde görebilirsin."),
         (7 * 24, "ogrenci", "degerlendir", Feedback.YES, ""),
     ], {}),
    ("mert", Kind.ISSUE, "Tesis", "Dolaplar kırık",
     "3. kattaki dolapların çoğunun kilidi kırık, eşyalarımızı bırakamıyoruz.",
     False, 10 * 24, [
         (9 * 24, "ece", "durum", Status.FORWARDED, "Okul yönetimine ilettik."),
         (4 * 24, "ece", "durum", Status.DONE, "Okul yönetimi 3. kattaki dolapları bu hafta onaracak."),
         (20, "ogrenci", "degerlendir", Feedback.NO, "2. kattaki dolaplar da kırık, onlar listede yok."),
     ], {}),
    ("mert", Kind.ISSUE, "Ders programı", "Cuma son ders çok geç bitiyor",
     "12. sınıflar için cuma günü son ders 16.30'da bitiyor; dershaneye yetişemiyoruz.",
     False, 14 * 24, [
         (13 * 24, "can", "durum", Status.REJECTED, "Ders programı Milli Eğitim saatlerine göre belirleniyor, Birliğin değiştirebileceği bir konu değil. Yine de 12. sınıf temsilcileriyle okul yönetimine ileteceğiz."),
     ], {}),
]

def ago(hours):
    return timezone.now() - timedelta(hours=hours)


class Command(BaseCommand):
    help = "Paylaşım akışı için örnek hesaplar ve paylaşımlar ekler (--sil ile kaldırır)."

    def add_arguments(self, parser):
        parser.add_argument("--sil", action="store_true", help="Bu komutun eklediği örnekleri sil.")

    @transaction.atomic
    def handle(self, *args, sil=False, **options):
        self.remove()
        if sil:
            self.stdout.write(self.style.SUCCESS("Örnek hesaplar ve paylaşımları silindi."))
            return

        users = {key: self.make_user(key, *spec) for key, spec in USERS.items()}
        # Deniz bu dönem sınıfını onaylamamış: ana sayfada "Sınıfın hâlâ … mı?" sorusu çıkar.
        User.objects.filter(pk=users["deniz"].pk).update(grade_confirmed_at=date(2025, 9, 10))
        topics = {t.name_tr: t for t in Topic.objects.all()}

        for author, kind, topic, title, body, anon, age, steps, extra in SUBMISSIONS:
            s = Submission.objects.create(
                author=users[author], kind=kind, title=title, body=body, is_anonymous=anon,
                topic=topics.get(topic) if topic else None, **extra,
            )
            created = ago(age)
            first = s.updates.create(status=Status.NEW)
            SubmissionUpdate.objects.filter(pk=first.pk).update(created_at=created)
            fields = {"created_at": created, "updated_at": created, "student_seen_at": created}
            for hours, who, what, value, note in steps:
                when = ago(hours)
                if what == "durum":
                    member = users[who]
                    u = s.updates.create(status=value, note=note, actor=member)
                    fields.update(status=value, union_activity_at=when, updated_at=when)
                    fields.setdefault("assignee", member)
                    fields.setdefault("assigned_at", when)
                    AuditEntry.objects.filter(pk=self.audit(member, AuditEntry.Action.STATUS, s, f"{Status(value).label}: {note}").pk).update(created_at=when)
                elif what == "yanit":
                    u = s.updates.create(status=fields.get("status", Status.NEW), note=note, from_student=True)
                    fields.update(student_replied_at=when, student_seen_at=when, updated_at=when)
                elif what == "ic":
                    n = InternalNote.objects.create(submission=s, author=users[who], body=note)
                    InternalNote.objects.filter(pk=n.pk).update(created_at=when)
                    AuditEntry.objects.filter(pk=self.audit(users[who], AuditEntry.Action.INTERNAL_NOTE, s, note[:120]).pk).update(created_at=when)
                    continue
                elif what == "degerlendir":
                    fields.update(feedback=value, feedback_at=when, student_seen_at=when)
                    if value == Feedback.NO:
                        u = s.updates.create(status=fields["status"], note=note or "Sonuç işime yaramadı.", from_student=True)
                        fields.update(student_replied_at=when)
                    else:
                        continue
                SubmissionUpdate.objects.filter(pk=u.pk).update(created_at=when)
            Submission.objects.filter(pk=s.pk).update(**fields)

        # Yalnızca Deniz ve Ayşe'nin gördüğü özel duyuru (e-postası gitmiş sayılır)
        a = Announcement.objects.create(
            title="Voleybol turnuvası: kaptanlar toplantısı",
            body="Turnuvaya kaydolan sınıfların kaptanları cuma 12.30'da spor salonunda toplanıyor. Takım listelerini yanında getir.",
            publish_at=ago(20), is_private=True,
        )
        for key in ("deniz", "ayse"):
            AnnouncementRecipient.objects.create(announcement=a, user=users[key], emailed_at=ago(20))

        self.stdout.write(self.style.SUCCESS(f"{len(SUBMISSIONS)} örnek paylaşım ve {len(USERS)} örnek hesap eklendi."))
        self.stdout.write(f"Şifre (hepsi için): {PASSWORD}")
        for key, (name, grade, member) in USERS.items():
            role = "Birlik üyesi" if member else "öğrenci"
            self.stdout.write(f"  {PREFIX + key + DOMAIN:<30} {name} ({role})")
        self.stdout.write("Silmek için: .venv/bin/python manage.py ornek_paylasim --sil")

    def audit(self, actor, action, submission, detail):
        return AuditEntry.objects.create(actor=actor, action=action, submission=submission, detail=detail[:300])

    def make_user(self, key, name, grade, member):
        email = f"{PREFIX}{key}{DOMAIN}"
        user = User.objects.create_user(email, PASSWORD, full_name=name, grade=grade)
        User.objects.filter(pk=user.pk).update(grade_confirmed_at=timezone.localdate())
        EmailAddress.objects.create(user=user, email=email, primary=True, verified=True)
        if member:
            user.groups.add(Group.objects.get(name=UNION_MEMBER_GROUP))
        return user

    def remove(self):
        users = User.objects.filter(email__startswith=PREFIX, email__endswith=DOMAIN)
        ids = {str(pk) for pk in users.values_list("pk", flat=True)}
        if not ids:
            return
        Announcement.objects.filter(is_private=True, deliveries__user__in=users).delete()
        Submission.objects.filter(author__in=users).delete()
        AuditEntry.objects.filter(actor__in=users).delete()
        InternalNote.objects.filter(author__in=users).delete()
        for session in Session.objects.all():
            if session.get_decoded().get("_auth_user_id") in ids:
                session.delete()
        users.delete()
