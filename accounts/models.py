from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _


class Grade(models.TextChoices):
    PREP = "hazirlik", _("Hazırlık")
    G9 = "9", _("9. sınıf")
    G10 = "10", _("10. sınıf")
    G11 = "11", _("11. sınıf")
    G12 = "12", _("12. sınıf")


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("E-posta adresi zorunludur.")
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields["is_staff"] = True
        extra_fields["is_superuser"] = True
        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Okul e-postasıyla giriş yapan hesap.

    Kullanıcı adı yoktur; giriş e-postayla yapılır. Ad ve soyad tek alanda tutulur.
    """

    username = None
    first_name = None
    last_name = None

    email = models.EmailField(_("e-posta"), unique=True)
    full_name = models.CharField(_("ad soyad"), max_length=100)
    grade = models.CharField(_("sınıf"), max_length=10, choices=Grade.choices, blank=True)
    privacy_consent_at = models.DateTimeField(
        _("aydınlatma metni onayı"),
        null=True,
        blank=True,
        help_text=_("Öğrencinin kayıt sırasında aydınlatma metnini onayladığı an."),
    )

    # Sınıf her eylül değişir; öğrenci yeni dönemde sınıfını onaylayana kadar hatırlatılır.
    grade_confirmed_at = models.DateField(_("sınıf onayı"), null=True, blank=True)

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    class Meta:
        verbose_name = _("hesap")
        verbose_name_plural = _("hesaplar")
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
        ]

    def save(self, *args, **kwargs):
        # E-posta her zaman küçük harfle saklanır; Ayse@... ile ayse@... aynı hesaptır.
        if self.email:
            self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def get_full_name(self):
        return self.full_name

    def get_short_name(self):
        return self.full_name.split(" ")[0] if self.full_name else self.email

    def __str__(self):
        return f"{self.full_name} <{self.email}>" if self.full_name else self.email

    @property
    def is_union_member(self):
        """Birlik üyesi ya da yöneticisi mi (Birlik panelini görebilir mi)?"""
        return self.groups.filter(name__in=[UNION_MEMBER_GROUP, UNION_ADMIN_GROUP]).exists()


# Roller yönetim panelinden bu gruplara eklenerek verilir (bkz. migrations/0003).
UNION_MEMBER_GROUP = "Birlik üyesi"
UNION_ADMIN_GROUP = "Birlik yöneticisi"


def user_display(user):
    return user.full_name or user.email


def school_year_start(today):
    """İçinde bulunulan öğretim yılının başlangıcı (1 Eylül)."""
    from datetime import date

    year = today.year if today.month >= 9 else today.year - 1
    return date(year, 9, 1)
