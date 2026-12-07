from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Announcement, AnnouncementRecipient, Event


class _SetCreator:
    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Event)
class EventAdmin(_SetCreator, admin.ModelAdmin):
    list_display = ("title", "starts_at", "location", "from_student_idea")
    list_filter = ("starts_at",)
    search_fields = ("title", "location", "description")
    date_hierarchy = "starts_at"
    autocomplete_fields = ("source_submission",)
    fields = ("title", "starts_at", "ends_at", "location", "description", "source_submission")

    @admin.display(boolean=True, description=_("öğrenci önerisi"))
    def from_student_idea(self, obj):
        return obj.from_student_idea


class RecipientInline(admin.TabularInline):
    """Özel duyurunun alıcıları; Birlik panelinden seçilir, burada yalnızca görünür."""

    model = AnnouncementRecipient
    fields = ("user", "emailed_at")
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Announcement)
class AnnouncementAdmin(_SetCreator, admin.ModelAdmin):
    list_display = ("title", "publish_at", "state", "is_private", "is_pinned", "is_archived")
    list_editable = ("is_pinned", "is_archived")
    list_filter = ("is_private", "is_pinned", "is_archived")
    inlines = [RecipientInline]
    search_fields = ("title", "body")
    date_hierarchy = "publish_at"
    autocomplete_fields = ("event",)
    fields = ("title", "body", "publish_at", "event", "is_pinned", "is_archived", "is_private", "notify_by_email")
    readonly_fields = ("is_private",)

    @admin.display(description=_("durum"))
    def state(self, obj):
        if obj.is_archived:
            return _("Arşivde")
        return _("Yayında") if obj.is_published else _("Planlandı")
