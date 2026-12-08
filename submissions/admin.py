from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Restriction, Submission, SubmissionDeletion, SubmissionUpdate, Topic


class RevealForm(forms.Form):
    reason = forms.CharField(
        label=_("Gerekçe"),
        min_length=20,
        max_length=300,
        widget=forms.Textarea(attrs={"rows": 4, "cols": 70}),
        help_text=_("Hangi güvenlik durumu nedeniyle kimliği açtığını yaz (en az 20 karakter). Bu gerekçe kalıcı olarak kayda geçer."),
    )
    confirm = forms.BooleanField(
        label=_("Bunun ciddi bir güvenlik durumu olduğunu ve işlemin kayda geçeceğini onaylıyorum."),
    )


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

    Gizli paylaşımlarda gönderen burada da gösterilmez. Yalnızca süper kullanıcı
    (site yöneticisi), gerekçe yazarak "Kimliği aç" sayfasından görebilir; her
    açılış işlem kaydına geçer ve Birlik panelinde görünür (gerekçesi hariç).
    """

    list_display = ("title", "kind", "status", "sender", "created_at")
    list_filter = ("kind", "status", "is_anonymous", "topic", ("hidden_at", admin.EmptyFieldListFilter))
    search_fields = ("title", "body")
    date_hierarchy = "created_at"
    inlines = [SubmissionUpdateInline]
    fields = (
        "kind", "title", "body", "sender", "is_anonymous", "status", "topic", "photo",
        "event_when", "event_audience", "event_wants_to_help",
        "sponsor_business", "sponsor_reason", "sponsor_contact",
        "hidden_at", "hidden_by", "hidden_reason", "created_at", "updated_at",
    )
    readonly_fields = fields

    @admin.display(description=_("gönderen"))
    def sender(self, obj):
        if not obj.is_anonymous:
            return obj.author
        url = reverse("admin:submissions_submission_reveal", args=[obj.pk])
        return format_html('{} · <a href="{}">{}</a>', _("Gizli gönderen"), url, _("Kimliği aç"))

    def get_urls(self):
        return [
            path("<int:pk>/kimlik/", self.admin_site.admin_view(self.reveal_view), name="submissions_submission_reveal"),
            *super().get_urls(),
        ]

    def reveal_view(self, request, pk):
        """Gizli gönderenin kimliğini gerekçeyle açar. Kimlik yalnızca bu yanıtta gösterilir;
        her açılış ayrı bir kayıttır."""
        from union.models import AuditEntry, log

        if not request.user.is_superuser:
            raise PermissionDenied
        submission = get_object_or_404(Submission.objects.select_related("author"), pk=pk, is_anonymous=True)
        form = RevealForm(request.POST or None)
        revealed = None
        if request.method == "POST" and form.is_valid():
            log(request.user, AuditEntry.Action.REVEAL, submission, form.cleaned_data["reason"])
            revealed = submission.author
        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "title": _("Gizli gönderenin kimliğini aç"),
            "submission": submission,
            "form": form,
            "revealed": revealed,
            "previous": submission.audit_entries.filter(action=AuditEntry.Action.REVEAL).select_related("actor"),
        }
        return TemplateResponse(request, "admin/submissions/reveal.html", context)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Restriction)
class RestrictionAdmin(admin.ModelAdmin):
    """Kısıtlamalar Birlik panelinden verilir; burada salt okunur."""

    list_display = ("user", "length", "starts_at", "ends_at", "lifted_at", "created_by")
    list_filter = ("length",)
    readonly_fields = [f.name for f in Restriction._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(SubmissionDeletion)
class SubmissionDeletionAdmin(admin.ModelAdmin):
    """Yalnızca günlük hak için tutulan iz; içerik yoktur. Değiştirilemez."""

    list_display = ("deleted_at", "kind", "submitted_at")
    list_filter = ("kind",)
    readonly_fields = ("user", "kind", "submitted_at", "deleted_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
