from django import forms
from django.utils.translation import gettext_lazy as _

from .images import clean_photo
from .models import Audience, Kind, Submission, Topic

COMMON = ["title", "body", "is_anonymous"]
FIELDS_BY_KIND = {
    Kind.ISSUE: ["topic", "photo"],
    Kind.EVENT: ["event_when", "event_audience", "event_wants_to_help"],
    Kind.SPONSOR: ["sponsor_business", "sponsor_reason", "sponsor_contact"],
    Kind.OTHER: [],
}
REQUIRED_BY_KIND = {
    Kind.ISSUE: ["topic"],
    Kind.EVENT: ["event_audience"],
    Kind.SPONSOR: ["sponsor_business", "sponsor_reason"],
    Kind.OTHER: [],
}

PLACEHOLDERS = {
    Kind.ISSUE: (_("Örn. Öğle arası kantin sırası çok uzun"), _("Ne zaman, nerede oluyor? Bir çözüm önerin varsa onu da yaz.")),
    Kind.EVENT: (_("Örn. Bahar şenliğinde açık hava sineması"), _("Nasıl bir etkinlik? Neden iyi bir fikir?")),
    Kind.SPONSOR: (_("Örn. Okulun yakınındaki kafe sponsor olabilir"), _("Bu işletme Birliğe nasıl destek olabilir?")),
    Kind.OTHER: (_("Kısaca konusu"), _("Fikrini ya da talebini anlat.")),
}
BODY_LABELS = {
    Kind.ISSUE: _("Ne oluyor?"),
    Kind.EVENT: _("Etkinliği anlat"),
    Kind.SPONSOR: _("Önerini anlat"),
    Kind.OTHER: _("Açıklama"),
}


class SubmissionForm(forms.ModelForm):
    """Tek bir paylaşım formu; gösterilen ve zorunlu alanlar türe göre değişir."""

    class Meta:
        model = Submission
        fields = COMMON + [f for fields in FIELDS_BY_KIND.values() for f in fields]
        labels = {
            "title": _("Başlık"),
            "is_anonymous": _("Adım Birliğe görünmesin"),
            "topic": _("Konu"),
            "photo": _("Fotoğraf"),
            "event_when": _("Ne zaman olabilir?"),
            "event_audience": _("Kimlere yönelik?"),
            "event_wants_to_help": _("Düzenlemeye yardım etmek isterim"),
            "sponsor_business": _("İşletmenin adı"),
            "sponsor_reason": _("Neden uygun?"),
            "sponsor_contact": _("Tanıdık ya da iletişim bilgisi"),
        }
        # Fotoğraf doğrulaması tamamen images.clean_photo'da: önce boyut, sonra biçim.
        field_classes = {"photo": forms.FileField}
        widgets = {
            "body": forms.Textarea(attrs={"rows": 6}),
            "sponsor_reason": forms.Textarea(attrs={"rows": 3}),
            "photo": forms.FileInput(attrs={"accept": "image/jpeg,image/png"}),
        }

    def __init__(self, *args, kind, **kwargs):
        super().__init__(*args, **kwargs)
        self.kind = Kind(kind)
        keep = set(COMMON) | set(FIELDS_BY_KIND[self.kind])
        for name in list(self.fields):
            if name not in keep:
                del self.fields[name]
        for name in REQUIRED_BY_KIND[self.kind]:
            self.fields[name].required = True

        title_ph, body_ph = PLACEHOLDERS[self.kind]
        self.fields["title"].widget.attrs.update(placeholder=title_ph, maxlength=80, autocomplete="off")
        self.fields["body"].label = BODY_LABELS[self.kind]
        self.fields["body"].widget.attrs.update(placeholder=body_ph, maxlength=1000)
        if "topic" in self.fields:
            self.fields["topic"].queryset = Topic.objects.filter(is_active=True)
            self.fields["topic"].empty_label = _("Seç…")
        if "event_audience" in self.fields:
            self.fields["event_audience"].choices = list(Audience.choices)
            self.fields["event_audience"].initial = Audience.ALL
        if "event_when" in self.fields:
            self.fields["event_when"].widget.attrs.update(placeholder=_("Örn. Mayıs, bahar şenliği haftası"))
        if "sponsor_reason" in self.fields:
            self.fields["sponsor_reason"].widget.attrs.update(
                placeholder=_("Örn. Öğrencilerin sık gittiği bir yer, turnuvaya ödül verebilir."), maxlength=400
            )

    def clean_title(self):
        return " ".join(self.cleaned_data["title"].split())

    def clean_body(self):
        return self.cleaned_data["body"].strip()

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if not photo:
            return None
        return clean_photo(photo)

    def save(self, commit=True):
        submission = super().save(commit=False)
        submission.kind = self.kind
        if commit:
            submission.save()
        return submission


class ReplyForm(forms.Form):
    """Öğrencinin Birliğe yanıtı (ek bilgi, soruya cevap)."""

    note = forms.CharField(
        label=_("Birliğe yanıt yaz"),
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 1000, "placeholder": _("Ek bilgi ya da Birliğin sorusuna yanıtın…")}),
        error_messages={"required": _("Boş yanıt gönderilemez.")},
    )


class FeedbackForm(forms.Form):
    """Sonuçlanan paylaşım için "işine yaradı mı?" sorusu."""

    answer = forms.ChoiceField(choices=[("evet", _("Evet")), ("hayir", _("Hayır"))])
    comment = forms.CharField(
        label=_("Ne eksik kaldı?"),
        required=False,
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 3, "maxlength": 500, "placeholder": _("İstersen kısaca yaz; Birlik görür.")}),
    )
