from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class AuditEntry(models.Model):
    """Birlik panelinde yapılan her işlemin kaydı: kim, ne zaman, neyi yaptı.

    Öğrenciler bu kaydı görmez. Birlik üyeleri bir paylaşımın kendi kaydını
    panelde, site yöneticisi tümünü yönetim panelinde görür. Kimlik açma
    kayıtlarının gerekçesi panelde gösterilmez (yalnızca site yöneticisi görür).
    """

    PRIVATE_DETAIL = {"kimlik"}

    class Action(models.TextChoices):
        STATUS = "durum", _("Durum değiştirdi")
        NOTE = "not", _("Not ekledi")
        EVENT = "etkinlik", _("Takvime dönüştürdü")
        GUIDANCE = "rehberlik", _("Rehberlik servisine aktardı")
        ANN_CREATE = "duyuru_ekle", _("Duyuru yayımladı")
        ANN_UPDATE = "duyuru_duzen", _("Duyuruyu düzenledi")
        ANN_DELETE = "duyuru_sil", _("Duyuruyu sildi")
        EVENT_CREATE = "etk_ekle", _("Etkinlik ekledi")
        EVENT_UPDATE = "etk_duzen", _("Etkinliği düzenledi")
        EVENT_DELETE = "etk_sil", _("Etkinliği sildi")
        EVENT_POSTPONE = "etk_ertele", _("Etkinliği erteledi")
        HIDE = "gizle", _("Paylaşımı gizledi")
        UNHIDE = "gizle_kaldir", _("Gizlemeyi kaldırdı")
        RESTRICT = "kisitla", _("Göndereni kısıtladı")
        UNRESTRICT = "kisit_kaldir", _("Kısıtlamayı kaldırdı")
        REVEAL = "kimlik", _("Gizli gönderenin kimliğini açtı")
        CLAIM = "ustlen", _("Paylaşımı üstlendi")
        RELEASE = "birak", _("Paylaşımı bıraktı")
        INTERNAL_NOTE = "ic_not", _("İç not ekledi")

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_("yapan"), null=True, on_delete=models.SET_NULL, related_name="+")
    action = models.CharField(_("işlem"), max_length=12, choices=Action.choices)
    submission = models.ForeignKey(
        "submissions.Submission", verbose_name=_("paylaşım"), null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_entries"
    )
    detail = models.CharField(_("ayrıntı"), max_length=300, blank=True)
    created_at = models.DateTimeField(_("zaman"), auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = _("işlem kaydı")
        verbose_name_plural = _("işlem kayıtları")

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M} · {self.get_action_display()}"

    @property
    def panel_detail(self):
        """Birlik panelinde gösterilecek ayrıntı."""
        return "" if self.action in self.PRIVATE_DETAIL else self.detail


class InternalNote(models.Model):
    """Birlik üyelerinin kendi aralarındaki not. Öğrenci hiçbir zaman görmez."""

    submission = models.ForeignKey("submissions.Submission", on_delete=models.CASCADE, related_name="internal_notes")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_("yazan"), null=True, on_delete=models.SET_NULL, related_name="+")
    body = models.TextField(_("not"), max_length=1000)
    created_at = models.DateTimeField(_("zaman"), auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = _("iç not")
        verbose_name_plural = _("iç notlar")

    def __str__(self):
        return f"#{self.submission_id} · {self.body[:40]}"


def log(actor, action, submission=None, detail=""):
    return AuditEntry.objects.create(actor=actor, action=action, submission=submission, detail=detail[:300])
