import re

from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Grade


class SignupExtraForm(forms.Form):
    """Kayıt formuna e-posta ve şifreye ek olarak gelen alanlar.

    allauth bu sınıfı kendi kayıt formunun temeli olarak kullanır
    (ACCOUNT_SIGNUP_FORM_CLASS). Alanlar AccountAdapter.save_user'da kaydedilir.
    """

    full_name = forms.CharField(
        label=_("Ad soyad"),
        max_length=100,
        widget=forms.TextInput(attrs={"autocomplete": "name"}),
    )
    grade = forms.ChoiceField(
        label=_("Sınıf"),
        choices=[("", _("Seç…"))] + list(Grade.choices),
    )
    consent = forms.BooleanField(
        label=_("Aydınlatma metnini okudum ve kabul ediyorum."),
        error_messages={"required": _("Devam etmek için aydınlatma metnini onaylamalısın.")},
    )

    def clean_full_name(self):
        name = re.sub(r"\s+", " ", self.cleaned_data["full_name"]).strip()
        if len(name.split(" ")) < 2:
            raise forms.ValidationError(_("Adını ve soyadını yaz."))
        return name

    def signup(self, request, user):
        # Alanlar adapter'da kaydedildi; allauth bu yöntemin var olmasını bekler.
        pass
