from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class UnionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "union"
    verbose_name = _("Birlik paneli")
