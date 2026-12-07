from allauth.account.adapter import DefaultAccountAdapter
from django.conf import settings
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _


class AccountAdapter(DefaultAccountAdapter):
    def clean_email(self, email):
        """Kayıt yalnızca okul e-postasıyla yapılabilir."""
        email = super().clean_email(email).strip().lower()
        domain = settings.SCHOOL_EMAIL_DOMAIN.lower()
        if not email.endswith("@" + domain):
            raise ValidationError(
                _("Yalnızca @%(domain)s ile biten okul e-postasıyla kayıt olunabilir.") % {"domain": domain}
            )
        return email

    def save_user(self, request, user, form, commit=True):
        user = super().save_user(request, user, form, commit=False)
        data = form.cleaned_data
        user.full_name = data["full_name"]
        user.grade = data["grade"]
        user.privacy_consent_at = timezone.now()
        user.grade_confirmed_at = timezone.localdate()
        if commit:
            user.save()
        return user

    def get_password_change_redirect_url(self, request):
        return reverse("accounts:profile")
