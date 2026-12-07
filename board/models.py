"""Birlikten öğrencilere: duyurular ve etkinlik takvimi."""
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class EventQuerySet(models.QuerySet):
    def upcoming(self):
        """Tarihi belli ve henüz bitmemiş etkinlikler."""
        now = timezone.now()
        return self.filter(date_tbd=False).filter(
            models.Q(ends_at__gte=now) | models.Q(ends_at__isnull=True, starts_at__gte=now)
        )

    def date_tbd(self):
        """Ertelenmiş ve yeni tarihi henüz belli olmayan etkinlikler."""
        return self.filter(date_tbd=True).order_by("starts_at")

    def in_range(self, start, end):
        return self.filter(date_tbd=False, starts_at__gte=start, starts_at__lt=end)


class Event(models.Model):
    title = models.CharField(_("etkinlik adı"), max_length=100)
    description = models.TextField(_("açıklama"), blank=True)
    location = models.CharField(_("yer"), max_length=100)
    starts_at = models.DateTimeField(_("başlangıç"))
    ends_at = models.DateTimeField(_("bitiş"), null=True, blank=True)
    source_submission = models.ForeignKey(
        "submissions.Submission",
        verbose_name=_("kaynak öneri"),
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="events",
        help_text=_("Etkinlik bir öğrenci önerisinden doğduysa. Etkinlikte “bir öğrenci önerisiyle düzenlendi” notu görünür."),
    )
    # Erteleme: etkinlik ertelendiyse bir önceki başlangıç zamanı, nedeni ve
    # yeni tarihin henüz belli olup olmadığı.
    postponed_from = models.DateTimeField(_("ertelenmeden önceki tarih"), null=True, blank=True)
    date_tbd = models.BooleanField(
        _("yeni tarih belli değil"), default=False, help_text=_("Ertelendi; yeni tarih daha sonra duyurulacak.")
    )
    status_note = models.CharField(_("erteleme nedeni"), max_length=300, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EventQuerySet.as_manager()

    class Meta:
        ordering = ["starts_at"]
        verbose_name = _("etkinlik")
        verbose_name_plural = _("etkinlikler")
        indexes = [models.Index(fields=["starts_at"])]

    def __str__(self):
        return self.title

    def clean(self):
        if self.ends_at and self.starts_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": _("Bitiş, başlangıçtan sonra olmalı.")})

    @property
    def from_student_idea(self):
        return self.source_submission_id is not None

    @property
    def is_past(self):
        if self.date_tbd:
            return False
        return (self.ends_at or self.starts_at) < timezone.now()

    @property
    def is_postponed(self):
        return self.postponed_from is not None or self.date_tbd

    @property
    def is_multiday(self):
        return bool(self.ends_at) and timezone.localdate(self.ends_at) != timezone.localdate(self.starts_at)


class AnnouncementQuerySet(models.QuerySet):
    def published(self):
        return self.filter(publish_at__lte=timezone.now())

    def current(self):
        return self.published().filter(is_archived=False).order_by("-is_pinned", "-publish_at")

    def archived(self):
        return self.published().filter(is_archived=True).order_by("-publish_at")

    def public(self):
        return self.filter(is_private=False)

    def for_user(self, user):
        """Herkese açık duyurular + kullanıcıya özel olanlar. Özel duyuruyu yalnızca alıcıları görür."""
        if not user.is_authenticated:
            return self.public()
        mine = AnnouncementRecipient.objects.filter(user=user).values("announcement")
        return self.filter(Q(is_private=False) | Q(pk__in=mine))


class Announcement(models.Model):
    class Kind(models.TextChoices):
        GENERAL = "genel", _("Duyuru")
        CANCELLED = "iptal", _("İptal edildi")
        POSTPONED = "ertelendi", _("Ertelendi")
        RESCHEDULED = "yeni_tarih", _("Yeni tarih belli")

    # Etkinlik bildirimlerinde metin "Etiket: değer" satırlarından oluşur; kartta
    # paragraf yerine sade bir liste olarak gösterilir.
    NOTICE_LABELS = ("Yeni tarih", "Eski tarih", "Planlanan tarih", "Yer", "Neden")

    title = models.CharField(_("başlık"), max_length=120)
    body = models.TextField(_("metin"))
    kind = models.CharField(_("tür"), max_length=12, choices=Kind.choices, default=Kind.GENERAL, editable=False)
    publish_at = models.DateTimeField(
        _("yayın zamanı"), default=timezone.now, help_text=_("İleri bir zaman seçilirse duyuru o an yayımlanır.")
    )
    is_pinned = models.BooleanField(_("en üste sabitle"), default=False)
    is_archived = models.BooleanField(_("arşivde"), default=False)
    event = models.ForeignKey(
        Event, verbose_name=_("bağlı etkinlik"), null=True, blank=True, on_delete=models.SET_NULL, related_name="announcements"
    )
    # Özel duyuru: yalnızca seçilen öğrenciler görür (Birlik paneli hepsini görür).
    is_private = models.BooleanField(_("özel duyuru"), default=False)
    recipients = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through="AnnouncementRecipient", blank=True,
        verbose_name=_("alıcılar"), related_name="private_announcements",
    )
    notify_by_email = models.BooleanField(_("e-postayla da bildir"), default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AnnouncementQuerySet.as_manager()

    class Meta:
        ordering = ["-is_pinned", "-publish_at"]
        verbose_name = _("duyuru")
        verbose_name_plural = _("duyurular")

    def __str__(self):
        return self.title

    @property
    def is_published(self):
        return self.publish_at <= timezone.now()

    @property
    def is_notice(self):
        """İptal/erteleme gibi etkinlik bildirimi mi?"""
        return self.kind != self.Kind.GENERAL

    @property
    def notice_lines(self):
        """Bildirim metni satırları: [(etiket, değer)]; etiketsiz satırda etiket boş."""
        lines = []
        for raw in self.body.splitlines():
            line = raw.strip()
            if not line:
                continue
            label, sep, value = line.partition(": ")
            lines.append((label, value) if sep and label in self.NOTICE_LABELS else ("", line))
        return lines

    @property
    def summary(self):
        """Tek satırlık özet (panel listesi için)."""
        if self.is_notice:
            return " · ".join(f"{k}: {v}" if k else v for k, v in self.notice_lines)
        return self.body

    @property
    def is_new(self):
        return self.is_published and timezone.now() - self.publish_at < timedelta(days=3)


class AnnouncementRecipient(models.Model):
    """Özel duyurunun bir alıcısı; e-postanın gidip gitmediği burada tutulur."""

    announcement = models.ForeignKey(Announcement, on_delete=models.CASCADE, related_name="deliveries")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_("öğrenci"), on_delete=models.CASCADE, related_name="+")
    emailed_at = models.DateTimeField(_("e-posta gönderildi"), null=True, blank=True)

    class Meta:
        verbose_name = _("duyuru alıcısı")
        verbose_name_plural = _("duyuru alıcıları")
        constraints = [models.UniqueConstraint(fields=["announcement", "user"], name="board_recipient_unique")]

    def __str__(self):
        return f"{self.announcement} → {self.user}"
