from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Submission, SubmissionUpdate, Topic


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("name_tr", "name_en", "order", "is_active")
    list_editable = ("order", "is_active")


class SubmissionUpdateInline(admin.TabularInline):
    model = SubmissionUpdate
    extra = 0
    fields = ("created_at", "status", "note")
    readonly_fields = ("created_at", "status", "note")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    """Site yöneticisi için salt okunur görünüm.

    Gizli paylaşımlarda gönderen burada da gösterilmez. Kimliğin açılması,
    kayda geçen ayrı bir işlem olarak aşama 6'da eklenecek.
    """

    list_display = ("title", "kind", "status", "sender", "created_at")
    list_filter = ("kind", "status", "is_anonymous", "topic")
    search_fields = ("title", "body")
    date_hierarchy = "created_at"
    inlines = [SubmissionUpdateInline]
    fields = (
        "kind", "title", "body", "sender", "is_anonymous", "status", "topic", "photo",
        "event_when", "event_audience", "event_wants_to_help",
        "sponsor_business", "sponsor_reason", "sponsor_contact", "created_at", "updated_at",
    )
    readonly_fields = fields

    @admin.display(description=_("gönderen"))
    def sender(self, obj):
        return _("Gizli gönderen") if obj.is_anonymous else obj.author

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
