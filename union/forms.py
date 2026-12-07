from datetime import datetime, timedelta

from django import forms
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from submissions.models import Kind, RestrictionLength, Status

# Birliğin seçebileceği durumlar. "Yeni" ve "Geri çekildi" yalnızca sistem ve öğrenci içindir.
UNION_STATUSES = [Status.IN_REVIEW, Status.FORWARDED, Status.ANSWERED, Status.DONE, Status.REJECTED]
KEEP = "ayni"


class StatusForm(forms.Form):
    status = forms.ChoiceField(label=_("Yeni durum"))
    note = forms.CharField(
        label=_("Öğrenciye açıklama"),
        widget=forms.Textarea(attrs={"rows": 4, "maxlength": 1000}),
        max_length=1000,
        error_messages={"required": _("Öğrenciye bir açıklama yaz. Durum değişikliği açıklamasız gönderilemez.")},
    )

    def __init__(self, *args, submission, **kwargs):
        super().__init__(*args, **kwargs)
        self.submission = submission
        choices = [(KEEP, _("Durumu değiştirme, yalnızca not ekle"))]
        choices += [(s.value, s.label) for s in UNION_STATUSES if s != submission.status]
        self.fields["status"].choices = choices
        self.fields["status"].initial = self.suggested_status()
        self.fields["note"].widget.attrs["placeholder"] = _("Öğrenci bunu paylaşımının sayfasında görecek ve e-postayla haberdar olacak.")

    def suggested_status(self):
        return {
            Status.NEW: Status.IN_REVIEW,
            Status.IN_REVIEW: Status.ANSWERED,
            Status.FORWARDED: Status.DONE,
        }.get(self.submission.status, KEEP)

    def clean(self):
        data = super().clean()
        if self.submission.status == Status.WITHDRAWN:
            raise forms.ValidationError(_("Öğrenci bu paylaşımı geri çekti; artık güncellenemez."))
        if data.get("status") == Status.REJECTED and not data.get("note"):
            self.add_error("note", _("Gerekçe yazmadan reddedemezsin."))
        return data

    @property
    def new_status(self):
        value = self.cleaned_data["status"]
        return self.submission.status if value == KEEP else Status(value)


class EventFromIdeaForm(forms.Form):
    """Kabul edilen etkinlik önerisini takvime ekler."""

    title = forms.CharField(label=_("Etkinlik adı"), max_length=100)
    date = forms.DateField(label=_("Tarih"), widget=forms.DateInput(attrs={"type": "date"}))
    start = forms.TimeField(label=_("Başlangıç"), widget=forms.TimeInput(attrs={"type": "time"}))
    end = forms.TimeField(label=_("Bitiş"), required=False, widget=forms.TimeInput(attrs={"type": "time"}))
    location = forms.CharField(label=_("Yer"), max_length=100)
    description = forms.CharField(label=_("Açıklama"), required=False, widget=forms.Textarea(attrs={"rows": 3}))
    note = forms.CharField(
        label=_("Öğrenciye açıklama"),
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
        help_text=_("Boş bırakılırsa öğrenciye “Önerin takvime alındı” yazılır."),
    )

    @classmethod
    def for_submission(cls, submission, data=None):
        initial = {
            "title": submission.title,
            "description": submission.body,
            "date": timezone.localdate() + timedelta(days=7),
            "start": "15:45",
        }
        return cls(data, initial=initial, prefix="ev")

    def clean(self):
        data = super().clean()
        if data.get("start") and data.get("end") and data["end"] <= data["start"]:
            self.add_error("end", _("Bitiş, başlangıçtan sonra olmalı."))
        return data

    def starts_at(self):
        return timezone.make_aware(datetime.combine(self.cleaned_data["date"], self.cleaned_data["start"]))

    def ends_at(self):
        end = self.cleaned_data.get("end")
        return timezone.make_aware(datetime.combine(self.cleaned_data["date"], end)) if end else None


def can_convert_to_event(submission):
    return (
        submission.kind == Kind.EVENT
        and not submission.is_hidden
        and submission.status not in (Status.REJECTED, Status.WITHDRAWN)
        and not submission.events.exists()
    )


# ---------- Aşama 5: duyuru ve etkinlik yönetimi (yalnızca Birlik yöneticisi) ----------

from board.models import Announcement, Event  # noqa: E402

DT_FORMAT = "%Y-%m-%dT%H:%M"


def _dt_widget():
    return forms.DateTimeInput(attrs={"type": "datetime-local"}, format=DT_FORMAT)


def students():
    """Özel duyurunun gönderilebileceği hesaplar: okul e-postalı, etkin hesaplar."""
    return get_user_model().objects.filter(
        is_active=True, email__iendswith="@" + settings.SCHOOL_EMAIL_DOMAIN
    ).order_by("full_name")


class AnnouncementForm(forms.ModelForm):
    EVERYONE, SELECTED = "herkes", "ozel"

    audience = forms.ChoiceField(
        label=_("Kimler görsün?"),
        choices=[(EVERYONE, _("Tüm öğrenciler")), (SELECTED, _("Belirli öğrenciler"))],
        initial=EVERYONE,
        required=False,  # boş gelirse herkese açık sayılır
        widget=forms.RadioSelect,
    )
    recipients = forms.ModelMultipleChoiceField(
        label=_("Öğrenciler"), queryset=students(), required=False, widget=forms.MultipleHiddenInput
    )

    class Meta:
        model = Announcement
        fields = ["title", "body", "publish_at", "event", "is_pinned", "is_archived", "notify_by_email"]
        labels = {
            "title": _("Başlık"),
            "body": _("Metin"),
            "publish_at": _("Yayın zamanı"),
            "event": _("Bağlı etkinlik"),
            "is_pinned": _("En üste sabitle"),
            "is_archived": _("Arşive al"),
        }
        widgets = {"body": forms.Textarea(attrs={"rows": 7}), "publish_at": _dt_widget()}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["publish_at"].input_formats = [DT_FORMAT]
        self.fields["publish_at"].help_text = _("Şimdiki zaman bırakılırsa hemen yayımlanır; ileri bir zaman seçilirse o an yayımlanır.")
        recent = timezone.now() - timedelta(days=30)
        self.fields["event"].queryset = Event.objects.filter(starts_at__gte=recent).order_by("starts_at")
        self.fields["event"].empty_label = _("Yok")
        self.fields["event"].required = False
        self.fields["title"].widget.attrs.update(maxlength=120)
        self.fields["recipients"].queryset = students()
        if self.instance.pk and self.instance.is_private:
            self.initial["audience"] = self.SELECTED
            self.initial["recipients"] = list(self.instance.recipients.values_list("pk", flat=True))
        if not self.instance.pk:
            self.fields.pop("is_archived")
            self.initial.setdefault("publish_at", timezone.localtime().replace(second=0, microsecond=0))

    @property
    def is_private(self):
        return (self["audience"].value() or self.EVERYONE) == self.SELECTED

    @property
    def selected_students(self):
        """Seçili öğrenciler (form yeniden gösterilirken çipleri çizmek için)."""
        ids = self["recipients"].value() or []
        return list(students().filter(pk__in=[i for i in ids if str(i).isdigit()]))

    def clean(self):
        data = super().clean()
        data["audience"] = data.get("audience") or self.EVERYONE
        if data["audience"] == self.SELECTED and not data.get("recipients"):
            self.add_error("recipients", _("En az bir öğrenci seç."))
        return data

    def save(self, commit=True):
        a = super().save(commit=False)
        a.is_private = self.cleaned_data["audience"] == self.SELECTED
        if commit:
            a.save()
            self.save_recipients(a)
        return a

    def save_recipients(self, a):
        """Alıcıları eşitler; önceden e-posta almış alıcıların kaydı korunur."""
        from board.models import AnnouncementRecipient

        wanted = {u.pk for u in self.cleaned_data["recipients"]} if a.is_private else set()
        AnnouncementRecipient.objects.filter(announcement=a).exclude(user_id__in=wanted).delete()
        have = set(AnnouncementRecipient.objects.filter(announcement=a).values_list("user_id", flat=True))
        AnnouncementRecipient.objects.bulk_create(
            [AnnouncementRecipient(announcement=a, user_id=pk) for pk in wanted - have]
        )


class EventForm(forms.ModelForm):
    announce = forms.BooleanField(
        label=_("Bu etkinlik için duyuru da yayımla"),
        required=False,
        help_text=_("Duyuru etkinliğe bağlanır; öğrenciler ana sayfadan etkinliğe geçebilir."),
    )

    class Meta:
        model = Event
        fields = ["title", "starts_at", "ends_at", "location", "description"]
        labels = {
            "title": _("Etkinlik adı"),
            "starts_at": _("Başlangıç"),
            "ends_at": _("Bitiş"),
            "location": _("Yer"),
            "description": _("Açıklama"),
        }
        widgets = {"starts_at": _dt_widget(), "ends_at": _dt_widget(), "description": forms.Textarea(attrs={"rows": 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("starts_at", "ends_at"):
            self.fields[name].input_formats = [DT_FORMAT]
        if self.instance.pk:
            self.fields.pop("announce")


class EventDeleteForm(forms.Form):
    """Etkinlik silme onayı. Yaklaşan bir etkinlik silinirse öğrencilere iptal duyurusu gider."""

    reason = forms.CharField(
        label=_("İptal nedeni"),
        required=False,
        max_length=300,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 300}),
        help_text=_("İsteğe bağlı. Yazarsan duyuruya eklenir; örneğin “Hava koşulları nedeniyle”."),
    )
    announce = forms.BooleanField(label=_("Öğrencilere iptal duyurusu yayımla"), required=False, initial=True)


class EventPostponeForm(forms.Form):
    """Etkinliği ertele: yeni tarih belliyse taşınır, değilse "tarih belli değil" olur.
    Tarihi belli olmayan bir etkinlik için aynı form yeni tarihi belirlemekte kullanılır."""

    DATE, TBD = "tarih", "belirsiz"
    mode = forms.ChoiceField(
        label=_("Yeni tarih"),
        choices=[(DATE, _("Yeni tarih belli")), (TBD, _("Yeni tarih daha sonra duyurulacak"))],
        widget=forms.RadioSelect,
        initial=DATE,
    )
    starts_at = forms.DateTimeField(label=_("Yeni başlangıç"), required=False, widget=_dt_widget(), input_formats=[DT_FORMAT])
    ends_at = forms.DateTimeField(
        label=_("Yeni bitiş"), required=False, widget=_dt_widget(), input_formats=[DT_FORMAT],
        help_text=_("Boş bırakılırsa etkinliğin süresi korunur."),
    )
    location = forms.CharField(label=_("Yer"), max_length=100)
    reason = forms.CharField(
        label=_("Erteleme nedeni"), required=False, max_length=300,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 300}),
        help_text=_("İsteğe bağlı. Yazarsan duyuruya ve etkinlik sayfasına eklenir."),
    )
    announce = forms.BooleanField(label=_("Öğrencilere duyuru yayımla"), required=False, initial=True)

    def __init__(self, *args, event, **kwargs):
        super().__init__(*args, **kwargs)
        self.event = event
        self.fields["location"].initial = event.location
        if event.date_tbd:
            # Tarihi belli olmayan etkinlik: tek seçenek yeni tarihi girmek
            self.fields["mode"].choices = [(self.DATE, _("Yeni tarih belli"))]

    def clean(self):
        data = super().clean()
        if data.get("mode") == self.DATE:
            start, end = data.get("starts_at"), data.get("ends_at")
            if not start:
                self.add_error("starts_at", _("Yeni başlangıç zamanını gir."))
            elif start <= timezone.now():
                self.add_error("starts_at", _("Yeni tarih ileride olmalı."))
            elif not self.event.date_tbd and start == self.event.starts_at:
                self.add_error("starts_at", _("Yeni tarih eskisiyle aynı."))
            if start and end and end <= start:
                self.add_error("ends_at", _("Bitiş, başlangıçtan sonra olmalı."))
        return data


# ---------------------------------------------------------------- aşama 6: moderasyon

class HideForm(forms.Form):
    """Uygunsuz paylaşımı gizleme. Gerekçe öğrenciye gösterilir."""

    reason = forms.CharField(
        label=_("Gizleme gerekçesi"),
        max_length=300,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 300}),
        help_text=_("Öğrenci bu gerekçeyi paylaşımının sayfasında görür ve e-postayla haberdar olur."),
        error_messages={"required": _("Gerekçe yazmadan gizleyemezsin.")},
    )


class RestrictForm(forms.Form):
    """Göndereni bir süre yeni paylaşım göndermekten alıkoyma (yalnızca Birlik yöneticisi)."""

    length = forms.ChoiceField(label=_("Süre"), choices=RestrictionLength.choices, initial=RestrictionLength.D1)
    reason = forms.CharField(
        label=_("Kısıtlama gerekçesi"),
        max_length=300,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 300}),
        help_text=_("Öğrenci bu gerekçeyi ve kısıtlamanın ne zaman biteceğini görür."),
        error_messages={"required": _("Gerekçe yazmadan kısıtlayamazsın.")},
    )


class InternalNoteForm(forms.Form):
    body = forms.CharField(
        label=_("İç not"),
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 1000, "placeholder": _("Yalnızca Birlik üyeleri görür; öğrenciye gitmez.")}),
        error_messages={"required": _("Boş not eklenemez.")},
    )
