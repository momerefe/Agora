"""Öğrencilerin Birliğe ilettiği paylaşımlar.

Gizlilik kuralı bu dosyada tek bir yerde uygulanır:
- Öğrencinin kendi paylaşımları: Submission.objects.mine(user)
- Bir paylaşımı kimlerin görebileceği: Submission.objects.visible_to(user)
  (sahibi ve Birlik üyeleri)
- Gönderenin kimliğini kimin görebileceği: Submission.sender_for(viewer)
Birlik paneli ve diğer tüm ekranlar bunları kullanmalıdır.

Moderasyon (aşama 6):
- Birlik üyesi uygunsuz bir paylaşımı gerekçe yazarak gizler (hidden_*).
- Birlik yöneticisi göndereni belirli bir süre paylaşım yapmaktan alıkoyar (Restriction).
"""
import uuid
from datetime import datetime, time, timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from accounts.models import Grade


class Topic(models.Model):
    """Sorun türündeki paylaşımların konusu (yemekhane, servis…)."""

    name_tr = models.CharField(_("ad (Türkçe)"), max_length=60)
    name_en = models.CharField(_("ad (İngilizce)"), max_length=60)
    order = models.PositiveSmallIntegerField(_("sıra"), default=0)
    is_active = models.BooleanField(_("formda göster"), default=True)

    class Meta:
        ordering = ["order", "name_tr"]
        verbose_name = _("sorun konusu")
        verbose_name_plural = _("sorun konuları")

    def __str__(self):
        return self.name_en if (get_language() or "tr").startswith("en") else self.name_tr


class Kind(models.TextChoices):
    ISSUE = "sorun", _("Sorun")
    EVENT = "etkinlik", _("Etkinlik önerisi")
    SPONSOR = "sponsorluk", _("Sponsorluk önerisi")
    OTHER = "diger", _("Diğer")


KIND_INFO = {
    Kind.ISSUE: {"icon": "alert", "desc": _("Okulda aksayan bir şey")},
    Kind.EVENT: {"icon": "calstar", "desc": _("Yapılmasını istediğin bir etkinlik")},
    Kind.SPONSOR: {"icon": "store", "desc": _("Birliğe sponsor olabilecek bir işletme")},
    Kind.OTHER: {"icon": "bubble", "desc": _("Bunlara uymayan fikir ve talepler")},
}


class Status(models.TextChoices):
    NEW = "yeni", _("Yeni")
    IN_REVIEW = "inceleniyor", _("İnceleniyor")
    FORWARDED = "iletildi", _("Okul yönetimine iletildi")
    DONE = "tamamlandi", _("Tamamlandı")
    ANSWERED = "yanitlandi", _("Yanıtlandı")
    REJECTED = "reddedildi", _("Reddedildi")
    WITHDRAWN = "geri_cekildi", _("Geri çekildi")


# Ana akış; Yanıtlandı, Reddedildi ve Geri çekildi bu akışın yan çıkışlarıdır.
FLOW = [Status.NEW, Status.IN_REVIEW, Status.FORWARDED, Status.DONE]
CLOSED = {Status.DONE, Status.ANSWERED, Status.REJECTED, Status.WITHDRAWN}

STATUS_HELP = {
    Status.NEW: _("Paylaşımın Birliğe ulaştı. Birlik en geç %(days)s gün içinde ilk yanıtı verecek."),
    Status.IN_REVIEW: _("Birlik paylaşımını inceliyor."),
    Status.FORWARDED: _("Birlik konuyu okul yönetimine iletti; oradan gelecek yanıtı bekliyor."),
    Status.DONE: _("Paylaşımın sonuçlandı."),
    Status.ANSWERED: _("Birlik paylaşımına yanıt verdi."),
    Status.REJECTED: _("Birlik bu paylaşımı gerekçesini yazarak kapattı."),
    Status.WITHDRAWN: _("Paylaşımını geri çektin."),
}


class Audience(models.TextChoices):
    ALL = "tum", _("Tüm lise")
    PREP = Grade.PREP.value, Grade.PREP.label
    G9 = Grade.G9.value, Grade.G9.label
    G10 = Grade.G10.value, Grade.G10.label
    G11 = Grade.G11.value, Grade.G11.label
    G12 = Grade.G12.value, Grade.G12.label


class SubmissionQuerySet(models.QuerySet):
    def mine(self, user):
        """Öğrencinin kendi paylaşımları (Paylaşımlarım, ana sayfa, geri çekme)."""
        if not user.is_authenticated:
            return self.none()
        return self.filter(author=user)

    def visible_to(self, user):
        """Kullanıcının görebileceği paylaşımlar: kendi paylaşımları; Birlik üyesiyse tümü."""
        if not user.is_authenticated:
            return self.none()
        if user.is_union_member:
            return self.all()
        return self.filter(author=user)

    def active(self):
        """Gizlenmemiş paylaşımlar (panelin olağan listeleri ve sayıları)."""
        return self.filter(hidden_at__isnull=True)

    def hidden(self):
        return self.filter(hidden_at__isnull=False)

    def created_today_by(self, user):
        start = timezone.make_aware(datetime.combine(timezone.localdate(), time.min))
        return self.filter(author=user, created_at__gte=start)


def photo_upload_to(instance, filename):
    # Özgün dosya adı (ör. öğrencinin adı) saklanmaz.
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"paylasimlar/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.{ext}"


class Submission(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("gönderen"), on_delete=models.CASCADE, related_name="submissions"
    )
    kind = models.CharField(_("tür"), max_length=12, choices=Kind.choices)
    title = models.CharField(_("başlık"), max_length=80)
    body = models.TextField(_("açıklama"), max_length=1000)
    is_anonymous = models.BooleanField(
        _("adı Birliğe gizli"),
        default=False,
        help_text=_("İşaretliyse Birlik üyeleri gönderenin kim olduğunu göremez."),
    )
    status = models.CharField(_("durum"), max_length=14, choices=Status.choices, default=Status.NEW)

    # Sorun
    topic = models.ForeignKey(Topic, verbose_name=_("konu"), null=True, blank=True, on_delete=models.PROTECT)
    photo = models.ImageField(_("fotoğraf"), upload_to=photo_upload_to, blank=True)
    # Etkinlik önerisi
    event_when = models.CharField(_("ne zaman olabilir"), max_length=80, blank=True)
    event_audience = models.CharField(_("kimlere yönelik"), max_length=10, choices=Audience.choices, blank=True)
    event_wants_to_help = models.BooleanField(_("düzenlemeye yardım etmek istiyor"), default=False)
    # Sponsorluk önerisi
    sponsor_business = models.CharField(_("işletmenin adı"), max_length=80, blank=True)
    sponsor_reason = models.TextField(_("neden uygun"), max_length=400, blank=True)
    sponsor_contact = models.CharField(
        _("tanıdık ya da iletişim bilgisi"),
        max_length=160,
        blank=True,
        help_text=_("Yalnızca Birlik görür; hiçbir yerde herkese açık gösterilmez."),
    )

    # Hassas içerik: Birlik bu paylaşımı okulun rehberlik servisine aktardı.
    referred_at = models.DateTimeField(_("rehberliğe aktarıldı"), null=True, blank=True)
    referred_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("aktaran"), null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    # Uygunsuz içerik: bir Birlik üyesi paylaşımı gerekçesini yazarak gizledi.
    # Gizlenen paylaşım işleme alınmaz; öğrenci gerekçeyi kendi sayfasında görür.
    hidden_at = models.DateTimeField(_("gizlendi"), null=True, blank=True)
    hidden_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("gizleyen"), null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    hidden_reason = models.CharField(_("gizleme gerekçesi"), max_length=300, blank=True)

    created_at = models.DateTimeField(_("gönderildi"), auto_now_add=True)
    updated_at = models.DateTimeField(_("son değişiklik"), auto_now=True)

    objects = SubmissionQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("paylaşım")
        verbose_name_plural = _("paylaşımlar")
        indexes = [
            models.Index(fields=["author", "-created_at"]),
            models.Index(fields=["status", "-created_at"]),
        ]

    def __str__(self):
        return self.title

    # --- gizlilik ---

    def sender_for(self, viewer):
        """Bu izleyiciye gösterilebilecek gönderen; gizliyse None."""
        if viewer is not None and viewer.pk == self.author_id:
            return self.author
        if self.is_anonymous:
            return None
        return self.author

    # --- durum ---

    @property
    def is_hidden(self):
        return self.hidden_at is not None

    @property
    def is_open(self):
        return not self.is_hidden and self.status not in CLOSED

    @property
    def can_withdraw(self):
        return self.status == Status.NEW and not self.is_hidden

    @property
    def kind_icon(self):
        return KIND_INFO[self.kind]["icon"]

    @property
    def status_help(self):
        text = STATUS_HELP[self.status]
        if self.status == Status.NEW:
            return text % {"days": settings.UNION_RESPONSE_TARGET_DAYS}
        return text

    def progress_steps(self):
        """Aşama çubuğu: [(durum kodu, etiket, "done" | "current" | "todo"), …]"""
        visited = []
        for update in self.updates.all():  # prefetch_related("updates") ile tek sorgu
            code = update.status
            if code not in visited:
                visited.append(code)
        if self.status not in visited:
            visited.append(self.status)
        if self.status in FLOW and self.status != Status.DONE:
            steps = [s for s in visited if s in FLOW]
            steps += [s for s in FLOW[FLOW.index(self.status) + 1 :] if s not in steps]
        else:
            steps = [s for s in visited if s in FLOW and s != self.status] + [self.status]
        current = steps.index(self.status)
        result = []
        for i, code in enumerate(steps):
            state = "done" if i < current else "current" if i == current else "todo"
            result.append((code, Status(code).label, state))
        return result

    def record(self, status, note="", actor=None):
        """Durumu değiştirir ve zaman çizelgesine yazar."""
        self.status = status
        self.save(update_fields=["status", "updated_at"])
        return self.updates.create(status=status, note=note, actor=actor)


class SubmissionUpdate(models.Model):
    """Paylaşımın zaman çizelgesindeki bir adım: durum değişikliği ve açıklaması."""

    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name="updates")
    status = models.CharField(_("durum"), max_length=14, choices=Status.choices)
    note = models.TextField(_("açıklama"), blank=True)
    # Boşsa sistem ya da öğrencinin kendisi; doluysa yanıtı yazan Birlik üyesi.
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("yazan"), null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        verbose_name = _("durum değişikliği")
        verbose_name_plural = _("durum değişiklikleri")

    def __str__(self):
        return f"{self.submission_id} → {self.status}"

    @property
    def display_note(self):
        """Birlik notu; boşsa sistemin olaya göre (seçili dilde) yazdığı açıklama."""
        if self.note:
            return self.note
        if self.actor_id is None:
            return SYSTEM_NOTES.get(self.status, "")
        return ""


# Sistemin kendi yazdığı adımlar veritabanına metin olarak kaydedilmez; dil
# değiştiğinde doğru dilde görünsünler diye burada tutulur.
SYSTEM_NOTES = {
    Status.NEW: _("Paylaşımın Birliğe ulaştı."),
    Status.WITHDRAWN: _("Paylaşımını geri çektin."),
}


# ---------------------------------------------------------------- kısıtlama

class RestrictionLength(models.TextChoices):
    H1 = "1s", _("1 saat")
    H8 = "8s", _("8 saat")
    D1 = "1g", _("1 gün")
    D3 = "3g", _("3 gün")
    D7 = "7g", _("7 gün")
    D15 = "15g", _("15 gün")
    M1 = "1a", _("1 ay")
    M2 = "2a", _("2 ay")


RESTRICTION_DELTAS = {
    RestrictionLength.H1: timedelta(hours=1),
    RestrictionLength.H8: timedelta(hours=8),
    RestrictionLength.D1: timedelta(days=1),
    RestrictionLength.D3: timedelta(days=3),
    RestrictionLength.D7: timedelta(days=7),
    RestrictionLength.D15: timedelta(days=15),
    RestrictionLength.M1: timedelta(days=30),
    RestrictionLength.M2: timedelta(days=60),
}


class RestrictionQuerySet(models.QuerySet):
    def active(self):
        return self.filter(lifted_at__isnull=True, ends_at__gt=timezone.now())

    def active_for(self, user):
        """Öğrencinin şu an süren kısıtlaması (birden çoksa en geç biteni) ya da None."""
        if not user.is_authenticated:
            return None
        return self.active().filter(user=user).order_by("-ends_at").first()


class Restriction(models.Model):
    """Öğrencinin belirli bir süre yeni paylaşım gönderememesi.

    Siteye girmeye, paylaşımlarını ve yanıtları görmeye devam eder. Gizli bir
    paylaşımdan verilen kısıtlamada Birlik öğrencinin kim olduğunu öğrenmez.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_("öğrenci"), on_delete=models.CASCADE, related_name="restrictions")
    submission = models.ForeignKey(
        Submission, verbose_name=_("kaynak paylaşım"), null=True, blank=True, on_delete=models.SET_NULL, related_name="restrictions"
    )
    # Kaynak paylaşım gizli gönderildiyse Birlik ekranlarında öğrencinin adı gösterilmez.
    sender_hidden = models.BooleanField(_("gönderen gizli"), default=False)
    length = models.CharField(_("süre"), max_length=4, choices=RestrictionLength.choices)
    reason = models.CharField(_("gerekçe"), max_length=300)
    starts_at = models.DateTimeField(_("başlangıç"), default=timezone.now)
    ends_at = models.DateTimeField(_("bitiş"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("kısıtlayan"), null=True, on_delete=models.SET_NULL, related_name="+"
    )
    lifted_at = models.DateTimeField(_("erken kaldırıldı"), null=True, blank=True)
    lifted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("kaldıran"), null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    objects = RestrictionQuerySet.as_manager()

    class Meta:
        ordering = ["-starts_at"]
        verbose_name = _("paylaşım kısıtlaması")
        verbose_name_plural = _("paylaşım kısıtlamaları")

    def __str__(self):
        return f"{self.user} · {self.get_length_display()}"

    def save(self, *args, **kwargs):
        if not self.ends_at:
            self.ends_at = self.starts_at + RESTRICTION_DELTAS[RestrictionLength(self.length)]
        super().save(*args, **kwargs)

    @property
    def is_active(self):
        return self.lifted_at is None and self.ends_at > timezone.now()
