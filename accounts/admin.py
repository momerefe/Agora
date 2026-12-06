from allauth.account.models import EmailAddress
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    ordering = ("email",)
    list_display = ("email", "full_name", "grade", "is_active", "is_staff", "date_joined")
    list_filter = ("grade", "is_active", "is_staff", "is_superuser", "groups")
    search_fields = ("email", "full_name")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (_("Kişisel bilgiler"), {"fields": ("full_name", "grade")}),
        (
            _("Yetkiler"),
            {
                "fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions"),
                "description": _(
                    "Birlik rolü vermek için hesabı “Birlik üyesi” ya da “Birlik yöneticisi” grubuna ekle. "
                    "“Personel” ve “süper kullanıcı” yalnızca site yöneticisi içindir."
                ),
            },
        ),
        (_("Tarihler"), {"fields": ("last_login", "date_joined", "privacy_consent_at")}),
    )
    readonly_fields = ("last_login", "date_joined", "privacy_consent_at")

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and "email" in form.changed_data:
            # Giriş sistemi e-postaları ayrı bir tabloda tutar. Eski adres orada
            # kalırsa o adres "kayıtlı" sayılır ve onunla yeni hesap açılamaz.
            EmailAddress.objects.filter(user=obj).exclude(email__iexact=obj.email).delete()
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "full_name", "grade", "password1", "password2")}),
    )
