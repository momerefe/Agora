from datetime import datetime, timedelta

from django import forms
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from submissions.models import Kind, Status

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
        and submission.status not in (Status.REJECTED, Status.WITHDRAWN)
        and not submission.events.exists()
    )


# ---------- Aşama 5: duyuru ve etkinlik yönetimi (yalnızca Birlik yöneticisi) ----------

from board.models import Announcement, Event  # noqa: E402

DT_FORMAT = "%Y-%m-%dT%H:%M"


def _dt_widget():
    return forms.DateTimeInput(attrs={"type": "datetime-local"}, format=DT_FORMAT)


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "body", "publish_at", "event", "is_pinned", "is_archived"]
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
        if not self.instance.pk:
            self.fields.pop("is_archived")
            self.initial.setdefault("publish_at", timezone.localtime().replace(second=0, microsecond=0))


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
