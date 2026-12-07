import logging
import re
from datetime import datetime, time, timedelta

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Max, Min, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy, ngettext
from django.views.decorators.http import require_POST

from accounts.models import UNION_ADMIN_GROUP, UNION_MEMBER_GROUP, User
from board.models import Announcement, Event
from submissions.models import CLOSED, KIND_INFO, Kind, Restriction, RestrictionLength, Status, Submission, SubmissionUpdate, Topic

from . import notify
from .forms import (
    AnnouncementForm, EventDeleteForm, EventForm, EventFromIdeaForm, EventPostponeForm, HideForm, InternalNoteForm, RestrictForm,
    StatusForm, can_convert_to_event, students,
)
from .models import AuditEntry, InternalNote, log
from .permissions import is_union_admin, union_admin_required, union_required

logger = logging.getLogger(__name__)

OPEN_STATUSES = [s for s in Status if s not in CLOSED]
RESOLVED = [Status.DONE, Status.ANSWERED, Status.REJECTED]


def _aware(d):
    return timezone.make_aware(datetime.combine(d, time.min))


def _panel(request, section, **extra):
    """Tüm panel sayfalarının ortak bağlamı (sol menü)."""
    return {"section": section, "is_admin": is_union_admin(request.user), **extra}


def _waiting_days(s):
    """Yanıtın beklendiği gün sayısı: öğrenci yazdıysa son yanıtından, yoksa gönderildiğinden beri."""
    since = s.student_replied_at if s.awaits_union else s.created_at
    return (timezone.localdate() - timezone.localdate(since)).days


def waiting_qs():
    """Birliğin yanıt borcu olan paylaşımlar: hiç yanıtlanmamış yeniler ve öğrencinin yazdıkları."""
    base = Submission.objects.active().exclude(status=Status.WITHDRAWN)
    never = base.filter(status=Status.NEW, union_activity_at__isnull=True)
    return never | base.awaiting_union()


def _human_duration(td):
    hours = td.total_seconds() / 3600
    if hours < 24:
        return _("%(n)s saat") % {"n": max(1, round(hours))}
    days = f"{hours / 24:.1f}".replace(".0", "").replace(".", ",")
    return _("%(n)s gün") % {"n": days}


# ---------------------------------------------------------------- genel bakış

@union_required
def dashboard(request):
    now = timezone.now()
    today = timezone.localdate()
    target = settings.UNION_RESPONSE_TARGET_DAYS

    active = Submission.objects.active()  # gizlenen paylaşımlar iş yükü sayılmaz
    counts = dict(active.values_list("status").annotate(n=Count("pk")))
    open_total = sum(counts.get(s, 0) for s in OPEN_STATUSES)
    waiting = list(waiting_qs().select_related("author", "topic"))
    overdue = sum(1 for s in waiting if _waiting_days(s) >= target)

    # İlk yanıt süresi: son 30 günde gelen paylaşımlarda Birliğin ilk notuna kadar geçen süre
    recent = Submission.objects.filter(created_at__gte=now - timedelta(days=30)).annotate(
        first_reply=Min("updates__created_at", filter=Q(updates__actor__isnull=False))
    )
    deltas = [s.first_reply - s.created_at for s in recent if s.first_reply]
    avg_first = _human_duration(sum(deltas, timedelta()) / len(deltas)) if deltas else None
    within = sum(1 for d in deltas if d <= timedelta(days=target))

    # Son 8 hafta: gelen ve sonuçlanan
    week0 = today - timedelta(days=today.weekday())
    weeks = []
    for i in range(7, -1, -1):
        start = week0 - timedelta(weeks=i)
        rng = (_aware(start), _aware(start + timedelta(days=7)))
        weeks.append({
            "start": start,
            "incoming": Submission.objects.filter(created_at__gte=rng[0], created_at__lt=rng[1]).count(),
            "resolved": SubmissionUpdate.objects.filter(status__in=RESOLVED, created_at__gte=rng[0], created_at__lt=rng[1])
            .values("submission").distinct().count(),
        })
    peak = max([1] + [max(w["incoming"], w["resolved"]) for w in weeks])
    for w in weeks:
        w["in_pct"] = round(w["incoming"] / peak * 100)
        w["res_pct"] = round(w["resolved"] / peak * 100)

    # Son 90 gün: türlere ve sorun konularına göre
    since90 = now - timedelta(days=90)
    by_kind = dict(Submission.objects.filter(created_at__gte=since90).values_list("kind").annotate(n=Count("pk")))
    kind_rows = [{"code": k.value, "label": k.label, "icon": KIND_INFO[k]["icon"], "n": by_kind.get(k, 0)} for k in Kind]
    kind_peak = max([1] + [r["n"] for r in kind_rows])
    for r in kind_rows:
        r["pct"] = round(r["n"] / kind_peak * 100)
    topics = list(
        Topic.objects.annotate(n=Count("submission", filter=Q(submission__created_at__gte=since90))).filter(n__gt=0).order_by("-n")[:5]
    )
    topic_peak = max([1] + [t.n for t in topics])

    oldest = sorted(waiting, key=_waiting_days, reverse=True)[:5]
    awaiting = active.awaiting_union().count()
    due_soon = sum(1 for s in waiting if _waiting_days(s) == target - 1)
    fb = dict(
        Submission.objects.filter(feedback_at__gte=since90)
        .exclude(feedback="").values_list("feedback").annotate(n=Count("pk"))
    )
    mine = active.filter(assignee=request.user).exclude(status__in=CLOSED).count()
    month_done = (
        SubmissionUpdate.objects.filter(status__in=RESOLVED, created_at__gte=_aware(today.replace(day=1)))
        .values("submission").distinct().count()
    )
    return render(
        request,
        "union/dashboard.html",
        _panel(
            request, "dashboard",
            stats={
                "new": counts.get(Status.NEW, 0),
                "waiting": len(waiting),
                "open": open_total,
                "overdue": overdue,
                "avg_first": avg_first,
                "within": within,
                "answered": len(deltas),
                "week_in": weeks[-1]["incoming"],
                "month_done": month_done,
                "awaiting": awaiting,
                "due_soon": due_soon,
                "fb_yes": fb.get("evet", 0),
                "fb_no": fb.get("hayir", 0),
                "mine": mine,
            },
            target=target,
            weeks=weeks,
            kind_rows=kind_rows,
            topics=[{"t": t, "pct": round(t.n / topic_peak * 100)} for t in topics],
            oldest=[{"s": s, "sender": s.sender_for(request.user), "days": _waiting_days(s)} for s in oldest],
            activity=AuditEntry.objects.select_related("actor", "submission")[:8],
            upcoming=Event.objects.upcoming()[:3],
            announcements=Announcement.objects.current().public()[:3],
        ),
    )


# ---------------------------------------------------------------- paylaşımlar

STATUS_TABS = [
    ("acik", gettext_lazy("Açık")),
    (Status.NEW.value, Status.NEW.label),
    (Status.IN_REVIEW.value, Status.IN_REVIEW.label),
    (Status.FORWARDED.value, gettext_lazy("Okul yönetiminde")),
    ("kapali", gettext_lazy("Sonuçlanan")),
    ("hepsi", gettext_lazy("Tümü")),
    ("yazdi", gettext_lazy("Öğrenci yazdı")),
    ("gizli", gettext_lazy("Gizlenenler")),
]


@union_required
def inbox(request):
    f = {
        "tur": request.GET.get("tur", ""),
        "durum": request.GET.get("durum", "acik"),
        "konu": request.GET.get("konu", ""),
        "q": request.GET.get("q", "").strip(),
        "sirala": request.GET.get("sirala", "yeni"),
        "kim": request.GET.get("kim", ""),
    }
    qs = Submission.objects.visible_to(request.user).select_related("author", "topic", "assignee")
    if f["tur"] in Kind.values:
        qs = qs.filter(kind=f["tur"])
    if f["konu"].isdigit():
        qs = qs.filter(topic_id=int(f["konu"]))
    if f["q"]:
        qs = qs.filter(Q(title__icontains=f["q"]) | Q(body__icontains=f["q"]))
    if f["kim"] == "ben":
        qs = qs.filter(assignee=request.user)
    elif f["kim"] == "sahipsiz":
        qs = qs.filter(assignee__isnull=True)
    hidden_count = qs.hidden().count()
    awaiting_count = qs.active().awaiting_union().count()
    qs, all_qs = qs.active(), qs
    status_counts = dict(qs.order_by().values_list("status").annotate(n=Count("pk")))
    if f["durum"] == "gizli":
        qs = all_qs.hidden()
    elif f["durum"] == "yazdi":
        qs = qs.awaiting_union()
    elif f["durum"] == "acik":
        qs = qs.filter(status__in=OPEN_STATUSES)
    elif f["durum"] == "kapali":
        qs = qs.filter(status__in=CLOSED)
    elif f["durum"] in Status.values:
        qs = qs.filter(status=f["durum"])

    order = "created_at" if f["sirala"] == "eski" else "-created_at"
    page = Paginator(qs.order_by(order), 25).get_page(request.GET.get("sayfa"))
    target = settings.UNION_RESPONSE_TARGET_DAYS
    rows = []
    for s in page.object_list:
        days = _waiting_days(s)
        waits = (s.status == Status.NEW and s.union_activity_at is None) or s.awaits_union
        rows.append({
            "s": s, "sender": s.sender_for(request.user), "days": days, "waits": waits and not s.is_hidden,
            "late": waits and days >= target, "soon": waits and days == target - 1,
        })

    tab_counts = {
        "acik": sum(status_counts.get(s, 0) for s in OPEN_STATUSES),
        "kapali": sum(status_counts.get(s, 0) for s in CLOSED),
        "hepsi": sum(status_counts.values()),
        "gizli": hidden_count,
        "yazdi": awaiting_count,
        **status_counts,
    }
    tabs = [{"code": c, "label": l, "n": tab_counts.get(c, 0)} for c, l in STATUS_TABS]

    keep = request.GET.copy()
    keep.pop("sayfa", None)
    without_status = keep.copy()
    without_status.pop("durum", None)
    return render(
        request,
        "union/inbox.html",
        _panel(
            request, "inbox",
            rows=rows, page=page, f=f, tabs=tabs, target=target,
            query=keep.urlencode(), query_wo_status=without_status.urlencode(),
            kinds=[(k.value, k.label) for k in Kind], topics=Topic.objects.all(),
        ),
    )


def _get(request, pk):
    return get_object_or_404(
        Submission.objects.visible_to(request.user)
        .select_related("author", "topic", "referred_by", "hidden_by", "assignee")
        .prefetch_related("updates"),
        pk=pk,
    )


def _detail_context(request, submission, status_form=None, event_form=None, hide_form=None, restrict_form=None, note_form=None):
    admin = is_union_admin(request.user)
    convertible = can_convert_to_event(submission)
    updatable = submission.status != Status.WITHDRAWN and not submission.is_hidden
    return _panel(
        request, "inbox",
        s=submission,
        sender=submission.sender_for(request.user),
        kind_info=KIND_INFO[submission.kind],
        steps=submission.progress_steps(),
        timeline=list(submission.updates.select_related("actor").order_by("-created_at", "-pk")),
        audit=submission.audit_entries.select_related("actor")[:20],
        events=list(submission.events.all()),
        status_form=status_form or (StatusForm(submission=submission) if updatable else None),
        convertible=convertible,
        event_form=event_form or (EventFromIdeaForm.for_submission(submission) if convertible and admin else None),
        waiting_days=_waiting_days(submission),
        hide_form=hide_form or HideForm(),
        note_form=note_form or InternalNoteForm(),
        internal_notes=submission.internal_notes.select_related("author")[:30],
        other_assignee=submission.assignee if submission.assignee_id and submission.assignee_id != request.user.pk else None,
        restrict_form=(restrict_form or RestrictForm()) if admin else None,
        can_restrict=admin and not submission.author.is_union_member,
        # Yalnızca bu paylaşımdan verilen kısıtlama gösterilir: başka paylaşımlardan verilen
        # kısıtlamayı burada göstermek gizli gönderenin kimliğini ele verebilir.
        restriction=submission.restrictions.active().select_related("created_by").first(),
    )


@union_required
def detail(request, pk):
    submission = _get(request, pk)
    return render(request, "union/detail.html", _detail_context(request, submission))


@union_required
@require_POST
def update_status(request, pk):
    submission = _get(request, pk)
    if submission.is_hidden:
        messages.error(request, _("Gizlenen paylaşım güncellenemez. Önce gizlemeyi kaldır."))
        return redirect("union:detail", pk=pk)
    form = StatusForm(request.POST, submission=submission)
    if not form.is_valid():
        messages.error(request, _("Güncelleme kaydedilmedi; formu kontrol et."))
        return render(request, "union/detail.html", _detail_context(request, submission, status_form=form), status=400)

    new_status, note = form.new_status, form.cleaned_data["note"]
    changed = new_status != submission.status
    with transaction.atomic():
        update = submission.record(new_status, note, actor=request.user)
        if changed:
            log(request.user, AuditEntry.Action.STATUS, submission, f"{Status(new_status).label}: {note}")
        else:
            log(request.user, AuditEntry.Action.NOTE, submission, note)
    notify.status_changed(request, submission, update, changed=changed)
    messages.success(request, _("Kaydedildi. Öğrenciye e-postayla bildirildi."))
    return redirect("union:detail", pk=pk)


@union_required
@require_POST
def convert_to_event(request, pk):
    submission = _get(request, pk)
    if not is_union_admin(request.user):
        raise Http404
    if not can_convert_to_event(submission):
        messages.error(request, _("Bu paylaşım takvime dönüştürülemez."))
        return redirect("union:detail", pk=pk)
    form = EventFromIdeaForm(request.POST, prefix="ev")
    if not form.is_valid():
        messages.error(request, _("Etkinlik eklenmedi; formu kontrol et."))
        return render(request, "union/detail.html", _detail_context(request, submission, event_form=form), status=400)

    note = form.cleaned_data["note"] or _("Önerin takvime alındı! Ayrıntılar etkinlik sayfasında.")
    with transaction.atomic():
        event = Event.objects.create(
            title=form.cleaned_data["title"],
            starts_at=form.starts_at(),
            ends_at=form.ends_at(),
            location=form.cleaned_data["location"],
            description=form.cleaned_data["description"],
            source_submission=submission,
            created_by=request.user,
        )
        update = submission.record(Status.DONE, note, actor=request.user)
        log(request.user, AuditEntry.Action.EVENT, submission, f"{event.title} · {timezone.localtime(event.starts_at):%d.%m.%Y %H:%M}")
    notify.status_changed(request, submission, update)
    messages.success(request, _("Etkinlik takvime eklendi ve öğrenciye bildirildi."))
    return redirect("union:detail", pk=pk)


@union_required
@require_POST
def refer_to_guidance(request, pk):
    submission = _get(request, pk)
    if submission.referred_at is None:
        submission.referred_at = timezone.now()
        submission.referred_by = request.user
        submission.save(update_fields=["referred_at", "referred_by", "updated_at"])
        log(request.user, AuditEntry.Action.GUIDANCE, submission, request.POST.get("reason", "").strip())
        messages.success(request, _("Rehberlik servisine aktarıldı olarak işaretlendi. Rehberlik servisiyle bugün iletişime geç."))
    return redirect("union:detail", pk=pk)


# ---------------------------------------------------------------- üstlenme ve iç notlar

@union_required
@require_POST
def claim(request, pk):
    """"Ben ilgileniyorum" / "Bırak". Başkası üstlendiyse devralınır (kayda geçer)."""
    submission = _get(request, pk)
    if submission.assignee_id == request.user.pk:
        submission.assignee, submission.assigned_at = None, None
        action, msg = AuditEntry.Action.RELEASE, _("Paylaşımı bıraktın; artık sahipsiz.")
        detail = ""
    else:
        previous = submission.assignee
        submission.assignee, submission.assigned_at = request.user, timezone.now()
        action, msg = AuditEntry.Action.CLAIM, _("Paylaşımı üstlendin. Diğer üyeler senin ilgilendiğini görür.")
        detail = f"{previous.full_name} yerine" if previous else ""
    submission.save(update_fields=["assignee", "assigned_at", "updated_at"])
    log(request.user, action, submission, detail)
    messages.success(request, msg)
    return redirect("union:detail", pk=pk)


@union_required
@require_POST
def internal_note(request, pk):
    submission = _get(request, pk)
    form = InternalNoteForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Not eklenmedi; boş olamaz."))
        return render(request, "union/detail.html", _detail_context(request, submission, note_form=form), status=400)
    body = form.cleaned_data["body"].strip()
    InternalNote.objects.create(submission=submission, author=request.user, body=body)
    log(request.user, AuditEntry.Action.INTERNAL_NOTE, submission, body[:120])
    messages.success(request, _("İç not eklendi. Öğrenci görmez."))
    return redirect(f"{reverse('union:detail', args=[pk])}#ic-notlar")


# ---------------------------------------------------------------- aşama 6: moderasyon

@union_required
@require_POST
def hide(request, pk):
    """Uygunsuz paylaşımı gizle: her Birlik üyesi, gerekçe yazarak. Öğrenci gerekçeyi görür."""
    submission = _get(request, pk)
    if submission.is_hidden:
        return redirect("union:detail", pk=pk)
    form = HideForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Paylaşım gizlenmedi; gerekçe yazmalısın."))
        return render(request, "union/detail.html", _detail_context(request, submission, hide_form=form), status=400)
    reason = form.cleaned_data["reason"].strip()
    with transaction.atomic():
        submission.hidden_at, submission.hidden_by, submission.hidden_reason = timezone.now(), request.user, reason
        submission.save(update_fields=["hidden_at", "hidden_by", "hidden_reason", "updated_at"])
        update = submission.record(
            submission.status, f"Paylaşımın gizlendi ve Birlik tarafından işleme alınmayacak. Gerekçe: {reason}", actor=request.user
        )
        log(request.user, AuditEntry.Action.HIDE, submission, reason)
    notify.status_changed(request, submission, update, changed=False)
    messages.success(request, _("Paylaşım gizlendi. Öğrenciye gerekçesiyle birlikte bildirildi."))
    return redirect("union:detail", pk=pk)


@union_required
@require_POST
def unhide(request, pk):
    submission = _get(request, pk)
    if not submission.is_hidden:
        return redirect("union:detail", pk=pk)
    with transaction.atomic():
        submission.hidden_at, submission.hidden_by, submission.hidden_reason = None, None, ""
        submission.save(update_fields=["hidden_at", "hidden_by", "hidden_reason", "updated_at"])
        update = submission.record(submission.status, "Paylaşımın yeniden işleme alındı.", actor=request.user)
        log(request.user, AuditEntry.Action.UNHIDE, submission)
    notify.status_changed(request, submission, update, changed=False)
    messages.success(request, _("Gizleme kaldırıldı; paylaşım yeniden listede."))
    return redirect("union:detail", pk=pk)


@union_admin_required
@require_POST
def restrict(request, pk):
    """Göndereni bir süre yeni paylaşım göndermekten alıkoy (yalnızca Birlik yöneticisi).
    Gizli gönderilmiş paylaşımda Birlik öğrencinin kim olduğunu öğrenmez."""
    submission = _get(request, pk)
    if submission.author.is_union_member:
        messages.error(request, _("Birlik üyeleri kısıtlanamaz."))
        return redirect("union:detail", pk=pk)
    form = RestrictForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Kısıtlama kaydedilmedi; formu kontrol et."))
        return render(request, "union/detail.html", _detail_context(request, submission, restrict_form=form), status=400)
    length = RestrictionLength(form.cleaned_data["length"])
    reason = form.cleaned_data["reason"].strip()
    with transaction.atomic():
        restriction = Restriction.objects.create(
            user=submission.author, submission=submission, sender_hidden=submission.is_anonymous,
            length=length, reason=reason, created_by=request.user,
        )
        log(request.user, AuditEntry.Action.RESTRICT, submission, f"{_restriction_length_tr(length)} · {reason}")
    notify.restricted(request, restriction)
    messages.success(request, _("Gönderen kısıtlandı ve e-postayla bilgilendirildi."))
    return redirect("union:detail", pk=pk)


def _restriction_length_tr(length):
    from django.utils import translation

    with translation.override("tr"):
        return str(RestrictionLength(length).label)


@union_admin_required
@require_POST
def unrestrict(request, rpk):
    restriction = get_object_or_404(Restriction.objects.active(), pk=rpk)
    restriction.lifted_at, restriction.lifted_by = timezone.now(), request.user
    restriction.save(update_fields=["lifted_at", "lifted_by"])
    log(request.user, AuditEntry.Action.UNRESTRICT, restriction.submission)
    messages.success(request, _("Kısıtlama kaldırıldı; öğrenci yeniden paylaşım gönderebilir."))
    if restriction.submission_id and request.POST.get("next") == "detail":
        return redirect("union:detail", pk=restriction.submission_id)
    return redirect("union:restrictions")


@union_admin_required
def restrictions(request):
    qs = Restriction.objects.select_related("user", "submission", "created_by", "lifted_by")
    active = list(qs.active().order_by("ends_at"))
    past = list(qs.exclude(pk__in=[r.pk for r in active])[:30])
    return render(request, "union/restrictions.html", _panel(request, "restrictions", active=active, past=past))


# ---------------------------------------------------------------- ekip ve işlem kaydı

@union_required
def team(request):
    since = timezone.now() - timedelta(days=30)
    members = list(
        User.objects.filter(groups__name__in=[UNION_MEMBER_GROUP, UNION_ADMIN_GROUP], is_active=True).distinct().order_by("full_name")
    )
    admins = set(User.objects.filter(groups__name=UNION_ADMIN_GROUP).values_list("pk", flat=True))
    replies = dict(
        SubmissionUpdate.objects.filter(actor__in=members, created_at__gte=since).values_list("actor").annotate(n=Count("pk"))
    )
    last = dict(AuditEntry.objects.filter(actor__in=members).values_list("actor").annotate(t=Max("created_at")))
    rows = [{"u": u, "admin": u.pk in admins, "replies": replies.get(u.pk, 0), "last": last.get(u.pk)} for u in members]
    rows.sort(key=lambda r: (-r["replies"], r["u"].full_name))
    return render(request, "union/team.html", _panel(request, "team", rows=rows, admin_count=len(admins & {r["u"].pk for r in rows})))


@union_required
def audit(request):
    action = request.GET.get("islem", "")
    actor = request.GET.get("kim", "")
    qs = AuditEntry.objects.select_related("actor", "submission")
    if action in AuditEntry.Action.values:
        qs = qs.filter(action=action)
    if actor.isdigit():
        qs = qs.filter(actor_id=int(actor))
    page = Paginator(qs, 30).get_page(request.GET.get("sayfa"))
    keep = request.GET.copy()
    keep.pop("sayfa", None)
    actors = User.objects.filter(pk__in=AuditEntry.objects.values("actor")).order_by("full_name")
    return render(
        request,
        "union/audit.html",
        _panel(
            request, "audit",
            page=page, actions=AuditEntry.Action.choices, actors=actors, f={"islem": action, "kim": actor}, query=keep.urlencode(),
        ),
    )


# ---------------------------------------------------------------- aşama 5: duyurular

@union_admin_required
def announcements(request):
    items = (
        Announcement.objects.select_related("event")
        .annotate(n_recipients=Count("deliveries"), n_emailed=Count("deliveries", filter=Q(deliveries__emailed_at__isnull=False)))
        .order_by("is_archived", "-is_pinned", "-publish_at")
    )
    return render(request, "union/announcements.html", _panel(request, "announcements", items=items, now=timezone.now()))


@union_admin_required
def announcement_edit(request, pk=None):
    instance = get_object_or_404(Announcement, pk=pk) if pk else None
    form = AnnouncementForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            a = form.save(commit=False)
            if not instance:
                a.created_by = request.user
            a.save()
            form.save_recipients(a)
            detail = a.title
            if a.is_private:
                detail += f" · özel: {a.deliveries.count()} öğrenci"
            log(request.user, AuditEntry.Action.ANN_UPDATE if instance else AuditEntry.Action.ANN_CREATE, None, detail)
        if a.publish_at > timezone.now():
            when = timezone.localtime(a.publish_at).strftime("%d.%m.%Y %H:%M")
            messages.success(request, _("Duyuru planlandı; %(when)s tarihinde yayımlanacak.") % {"when": when})
        else:
            messages.success(request, _("Duyuru kaydedildi ve yayında."))
        if a.is_private and a.notify_by_email and a.is_published:
            try:
                sent = notify.private_announcement(a)
            except Exception:  # e-posta sunucusu yanıt vermezse duyuru yine de yayında kalır
                logger.exception("Özel duyuru e-postası gönderilemedi (duyuru %s)", a.pk)
                messages.warning(request, _("E-posta gönderilemedi; duyuru sitede görünüyor. E-postalar daha sonra yeniden denenecek."))
            else:
                if sent:
                    messages.success(request, ngettext(
                        "Duyuru %(n)s öğrenciye e-postayla da gönderildi.",
                        "Duyuru %(n)s öğrenciye e-postayla da gönderildi.", sent) % {"n": sent})
        return redirect("union:announcements")
    return render(request, "union/announcement_form.html", _panel(request, "announcements", form=form, instance=instance))


@union_admin_required
def student_search(request):
    """Özel duyuru alıcısı seçmek için öğrenci arama (JSON). Yalnızca Birlik yöneticisi."""
    q = request.GET.get("q", "").strip()
    tokens = [t for t in re.split(r"[\s,;]+", q) if t]
    qs = students()
    if len(tokens) > 1 and all("@" in t for t in tokens):
        # Yapıştırılan e-posta listesi: tam eşleşmeler
        qs = qs.filter(email__in=[t.lower().strip("<>") for t in tokens])[:200]
    elif len(q) >= 2:
        qs = qs.filter(Q(full_name__icontains=q) | Q(email__icontains=q))[:10]
    else:
        qs = qs.none()
    return JsonResponse({
        "results": [
            {"id": u.pk, "name": u.full_name or u.email, "grade": u.get_grade_display(), "email": u.email}
            for u in qs
        ]
    })


@union_admin_required
@require_POST
def announcement_action(request, pk, action):
    a = get_object_or_404(Announcement, pk=pk)
    if action == "sabitle":
        a.is_pinned = not a.is_pinned
        a.save(update_fields=["is_pinned", "updated_at"])
        log(request.user, AuditEntry.Action.ANN_UPDATE, None, f"{a.title} · {'sabitlendi' if a.is_pinned else 'sabitleme kaldırıldı'}")
    elif action == "arsiv":
        a.is_archived = not a.is_archived
        if a.is_archived:
            a.is_pinned = False
        a.save(update_fields=["is_archived", "is_pinned", "updated_at"])
        log(request.user, AuditEntry.Action.ANN_UPDATE, None, f"{a.title} · {'arşive alındı' if a.is_archived else 'arşivden çıkarıldı'}")
    elif action == "sil":
        log(request.user, AuditEntry.Action.ANN_DELETE, None, a.title)
        a.delete()
        messages.success(request, _("Duyuru silindi."))
    else:
        raise Http404
    return redirect("union:announcements")


# ---------------------------------------------------------------- aşama 5: etkinlikler

@union_admin_required
def events(request):
    upcoming = list(Event.objects.upcoming().select_related("source_submission").annotate(ann=Count("announcements")))
    tbd = list(Event.objects.date_tbd().annotate(ann=Count("announcements")))
    past = (
        Event.objects.filter(date_tbd=False).exclude(pk__in=[e.pk for e in upcoming])
        .order_by("-starts_at").annotate(ann=Count("announcements"))[:20]
    )
    return render(request, "union/events.html", _panel(request, "events", upcoming=upcoming, tbd=tbd, past=past))


@union_admin_required
def event_edit(request, pk=None):
    instance = get_object_or_404(Event, pk=pk) if pk else None
    form = EventForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            e = form.save(commit=False)
            if not instance:
                e.created_by = request.user
            e.save()
            log(request.user, AuditEntry.Action.EVENT_UPDATE if instance else AuditEntry.Action.EVENT_CREATE, None, e.title)
            if not instance and form.cleaned_data.get("announce"):
                when = timezone.localtime(e.starts_at)
                Announcement.objects.create(
                    title=e.title, body=e.description or f"{when:%d.%m.%Y %H:%M} · {e.location}", event=e, created_by=request.user
                )
                log(request.user, AuditEntry.Action.ANN_CREATE, None, e.title)
        messages.success(request, _("Etkinlik kaydedildi."))
        return redirect("union:events")
    return render(request, "union/event_form.html", _panel(request, "events", form=form, instance=instance))


def _tr_when(dt):
    """Duyurularda kullanılan Türkçe tarih: 13 Aralık Pazar, 14:00"""
    from django.utils import dateformat, translation

    with translation.override("tr"):
        return dateformat.format(timezone.localtime(dt), "j F l, H:i")


def _notice_body(*lines):
    """Bildirim metni: boş olmayan satırlar alt alta ("Etiket: değer")."""
    return "\n".join(line for line in lines if line)


def _cancellation_text(event, reason):
    """İptal bildirimi: (başlık, metin). Birlik içeriği gibi Türkçe saklanır."""
    if event.date_tbd:
        # Ertelenmiş ve yeni tarihi belli olmayan etkinlik: eski tarihi "planlanan" diye yazmayalım.
        body = _notice_body("Ertelenmişti; yeni bir tarihte de yapılmayacak.", reason and f"Neden: {reason}")
    else:
        body = _notice_body(f"Planlanan tarih: {_tr_when(event.starts_at)}", f"Yer: {event.location}", reason and f"Neden: {reason}")
    return event.title[:120], body


@union_admin_required
def event_delete(request, pk):
    """Silme onayı. Yaklaşan etkinlik silinirse öğrencilere iptal duyurusu yayımlanır,
    etkinliğe bağlı eski duyurular arşive alınır ve etkinlik bir öğrenci önerisinden
    doğduysa öneren öğrenciye bildirilir."""
    event = get_object_or_404(Event.objects.select_related("source_submission__author"), pk=pk)
    upcoming = not event.is_past
    form = EventDeleteForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        reason = form.cleaned_data["reason"].strip()
        announce = upcoming and form.cleaned_data["announce"]
        source = event.source_submission
        with transaction.atomic():
            details = [event.title]
            if upcoming:
                archived = event.announcements.filter(is_archived=False).update(is_archived=True, is_pinned=False)
                if archived:
                    details.append(f"{archived} bağlı duyuru arşive alındı")
            if announce:
                title, body = _cancellation_text(event, reason)
                Announcement.objects.create(title=title, body=body, kind=Announcement.Kind.CANCELLED, created_by=request.user)
                details.append("iptal duyurusu yayımlandı")
                log(request.user, AuditEntry.Action.ANN_CREATE, None, f"İptal edildi: {title}")
            update = None
            if upcoming and source:
                note = f"Önerinden doğan “{event.title}” etkinliği iptal edildi." + (f" Neden: {reason}" if reason else "")
                update = source.record(source.status, note, actor=request.user)
            log(request.user, AuditEntry.Action.EVENT_DELETE, source, " · ".join(details))
            event.delete()
        if update:
            notify.status_changed(request, source, update, changed=False)
        if announce:
            messages.success(request, _("Etkinlik silindi ve öğrencilere iptal duyurusu yayımlandı."))
        else:
            messages.success(request, _("Etkinlik takvimden silindi."))
        return redirect("union:events")
    return render(request, "union/event_delete.html", _panel(request, "events", event=event, upcoming=upcoming, form=form))


def _postpone_text(event, old_start, was_tbd, reason):
    """Erteleme bildirimi: (tür, başlık, metin). Türkçe saklanır."""
    new = "Daha sonra duyurulacak" if event.date_tbd else _tr_when(event.starts_at)
    if was_tbd:
        kind = Announcement.Kind.RESCHEDULED
        body = _notice_body(f"Yeni tarih: {new}", f"Yer: {event.location}", reason and f"Neden: {reason}")
    else:
        kind = Announcement.Kind.POSTPONED
        body = _notice_body(
            f"Yeni tarih: {new}",
            f"Eski tarih: {_tr_when(old_start)}",
            not event.date_tbd and f"Yer: {event.location}",
            reason and f"Neden: {reason}",
        )
    return kind, event.title[:120], body


@union_admin_required
def event_postpone(request, pk):
    """Etkinliği ertele ya da tarihi belli olmayan ertelenmiş etkinliğe yeni tarih ver.
    Bağlı eski duyurular arşive alınır, istenirse öğrencilere duyuru gider, etkinlik bir
    öğrenci önerisinden doğduysa öneren öğrenciye bildirilir."""
    event = get_object_or_404(Event.objects.select_related("source_submission__author"), pk=pk)
    if event.is_past:
        messages.error(request, _("Geçmiş bir etkinlik ertelenemez."))
        return redirect("union:events")
    form = EventPostponeForm(request.POST if request.method == "POST" else None, event=event)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        was_tbd, old_start, old_end = event.date_tbd, event.starts_at, event.ends_at
        reason = data["reason"].strip()
        source = event.source_submission
        with transaction.atomic():
            if not was_tbd:
                event.postponed_from = old_start
            if data["mode"] == EventPostponeForm.DATE:
                new_start = data["starts_at"]
                new_end = data["ends_at"] or (new_start + (old_end - old_start) if old_end else None)
                event.starts_at, event.ends_at, event.date_tbd = new_start, new_end, False
            else:
                event.date_tbd = True
            event.location = data["location"]
            if reason:
                event.status_note = reason
            event.save()

            details = [event.title, "yeni tarih: " + (_tr_when(event.starts_at) if not event.date_tbd else "belli değil")]
            archived = event.announcements.filter(is_archived=False).update(is_archived=True, is_pinned=False)
            if archived:
                details.append(f"{archived} bağlı duyuru arşive alındı")
            if data["announce"]:
                kind, title, body = _postpone_text(event, old_start, was_tbd, reason)
                Announcement.objects.create(title=title, body=body, kind=kind, event=event, created_by=request.user)
                details.append("duyuru yayımlandı")
                log(request.user, AuditEntry.Action.ANN_CREATE, None, ("Yeni tarih belli oldu: " if was_tbd else "Ertelendi: ") + title)
            update = None
            if source:
                when = "Yeni tarih daha sonra duyurulacak." if event.date_tbd else f"Yeni tarih: {_tr_when(event.starts_at)}, {event.location}."
                verb = "etkinliğinin yeni tarihi belli oldu" if was_tbd else "etkinliği ertelendi"
                note = f"Önerinden doğan “{event.title}” {verb}. {when}" + (f" Neden: {reason}" if reason else "")
                update = source.record(source.status, note, actor=request.user)
            log(request.user, AuditEntry.Action.EVENT_POSTPONE, source, " · ".join(details))
        if update:
            notify.status_changed(request, source, update, changed=False)
        messages.success(request, _("Etkinlik güncellendi.") + (" " + _("Öğrencilere duyuru yayımlandı.") if data["announce"] else ""))
        return redirect("union:events")
    return render(request, "union/event_postpone.html", _panel(request, "events", event=event, form=form))
