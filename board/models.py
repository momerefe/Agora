"""Birlikten öğrencilere: duyurular ve etkinlik takvimi."""
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class EventQuerySet(models.QuerySet):
    def upcoming(self):
        now = timezone.now()
        return self.filter(models.Q(ends_at__gte=now) | models.Q(ends_at__isnull=True, starts_at__gte=now))

    def in_range(self, start, end):
        return self.filter(starts_at__gte=start, starts_at__lt=end)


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
        return (self.ends_at or self.starts_at) < timezone.now()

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


class Announcement(models.Model):
    title = models.CharField(_("başlık"), max_length=120)
    body = models.TextField(_("metin"))
    publish_at = models.DateTimeField(
        _("yayın zamanı"), default=timezone.now, help_text=_("İleri bir zaman seçilirse duyuru o an yayımlanır.")
    )
    is_pinned = models.BooleanField(_("en üste sabitle"), default=False)
    is_archived = models.BooleanField(_("arşivde"), default=False)
    event = models.ForeignKey(
        Event, verbose_name=_("bağlı etkinlik"), null=True, blank=True, on_delete=models.SET_NULL, related_name="announcements"
    )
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
    def is_new(self):
        return self.is_published and timezone.now() - self.publish_at < timedelta(days=3)
