from django.contrib import admin

from .models import AuditEntry


@admin.register(AuditEntry)
class AuditEntryAdmin(admin.ModelAdmin):
    """Salt okunur: kayıtlar değiştirilemez ve silinemez."""

    list_display = ("created_at", "actor", "action", "submission", "detail")
    list_filter = ("action",)
    date_hierarchy = "created_at"
    search_fields = ("detail", "actor__full_name", "actor__email")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
