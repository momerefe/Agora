import logging
import mimetypes

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import FeedbackForm, ReplyForm, SubmissionForm
from .models import KIND_INFO, Feedback, Kind, Restriction, Status, Submission, SubmissionDeletion

logger = logging.getLogger(__name__)


def remaining_today(user):
    # Bugün gönderip sonra sildikleri de sayılır: "gönder, sil, yeniden gönder" ile sınır aşılmaz.
    today = Submission.objects.created_today_by(user)
    deleted = SubmissionDeletion.objects.filter(user=user, submitted_at__date=timezone.localdate())
    used = today.count() + deleted.count()
    return max(0, settings.SUBMISSIONS_DAILY_LIMIT - used)


def quota_context(user):
    """Günlük hak ve (varsa) süren kısıtlama. Kısıtlı öğrencinin hakkı 0 sayılır."""
    restriction = Restriction.objects.active_for(user)
    remaining = 0 if restriction else remaining_today(user)
    limit = settings.SUBMISSIONS_DAILY_LIMIT
    return {"remaining": remaining, "quota_dots": [i < remaining for i in range(limit)], "restriction": restriction}


def kind_cards():
    return [{"code": k.value, "label": k.label, **KIND_INFO[k]} for k in Kind]


@login_required
def choose(request):
    return render(request, "submissions/choose.html", {"kinds": kind_cards(), **quota_context(request.user)})


@login_required
def create(request, kind):
    if kind not in Kind.values:
        raise Http404
    kind = Kind(kind)
    quota = quota_context(request.user)

    if request.method == "POST" and quota["remaining"] > 0:
        form = SubmissionForm(request.POST, request.FILES, kind=kind)
        if form.is_valid():
            with transaction.atomic():
                submission = form.save(commit=False)
                submission.author = request.user
                submission.save()
                submission.updates.create(status=Status.NEW)
            messages.success(request, _("Paylaşımın Birliğe ulaştı. Durumunu bu sayfadan izleyebilirsin."))
            return redirect("submissions:detail", pk=submission.pk)
    else:
        form = SubmissionForm(kind=kind)

    return render(
        request,
        "submissions/form.html",
        {"form": form, "kind": kind, "kind_info": KIND_INFO[kind], "kinds": kind_cards(), **quota},
    )


@login_required
def my_list(request):
    submissions = list(Submission.objects.mine(request.user).select_related("topic").prefetch_related("updates"))
    return render(
        request,
        "submissions/list.html",
        {
            "open_items": [s for s in submissions if s.is_open],
            "closed_items": [s for s in submissions if not s.is_open],
            "total": len(submissions),
        },
    )


# Birliğin yanıtını beklemeden üst üste gönderilebilecek en fazla öğrenci yanıtı
MAX_UNANSWERED_REPLIES = 3


def _reply_block(user, submission):
    """Öğrenci şu an yanıt yazamıyorsa nedeni; yazabiliyorsa None."""
    if not submission.can_reply:
        return "closed"
    if Restriction.objects.active_for(user):
        return "restricted"
    last = list(submission.updates.order_by("-created_at", "-pk")[:MAX_UNANSWERED_REPLIES])
    if len(last) == MAX_UNANSWERED_REPLIES and all(u.from_student for u in last):
        return "wait"
    return None


def _detail(request, submission, reply_form=None, feedback_form=None, status=200):
    seen_before = submission.student_seen_at
    # Öğrenci sayfayı açtı: Birliğin yanıtları okundu sayılır (updated_at değişmesin diye update()).
    Submission.objects.filter(pk=submission.pk).update(student_seen_at=timezone.now())
    block = _reply_block(request.user, submission)
    return render(
        request,
        "submissions/detail.html",
        {
            "s": submission,
            "steps": submission.progress_steps(),
            "timeline": list(submission.updates.all().order_by("-created_at", "-pk")),
            "events": list(submission.events.all()),
            "seen_before": seen_before,
            "reply_block": block,
            "reply_form": reply_form or (ReplyForm() if block is None else None),
            "feedback_form": feedback_form or (FeedbackForm() if submission.asks_feedback else None),
        },
        status=status,
    )


@login_required
def detail(request, pk):
    submission = get_object_or_404(Submission.objects.mine(request.user).select_related("topic"), pk=pk)
    return _detail(request, submission)


@login_required
@require_POST
def reply(request, pk):
    submission = get_object_or_404(Submission.objects.mine(request.user), pk=pk)
    if _reply_block(request.user, submission):
        messages.error(request, _("Şu an bu paylaşıma yanıt yazamazsın."))
        return redirect("submissions:detail", pk=pk)
    form = ReplyForm(request.POST)
    if not form.is_valid():
        return _detail(request, submission, reply_form=form, status=400)
    submission.student_reply(form.cleaned_data["note"].strip())
    messages.success(request, _("Yanıtın Birliğe iletildi."))
    return redirect("submissions:detail", pk=pk)


@login_required
@require_POST
def feedback(request, pk):
    submission = get_object_or_404(Submission.objects.mine(request.user), pk=pk)
    if not submission.asks_feedback:
        return redirect("submissions:detail", pk=pk)
    form = FeedbackForm(request.POST)
    if not form.is_valid():
        return _detail(request, submission, feedback_form=form, status=400)
    answer, comment = form.cleaned_data["answer"], form.cleaned_data["comment"].strip()
    with transaction.atomic():
        submission.feedback, submission.feedback_at = answer, timezone.now()
        submission.save(update_fields=["feedback", "feedback_at", "updated_at"])
        if answer == Feedback.NO:
            # Birlik "Öğrenci yazdı" listesinde görsün; yorum varsa yazışmaya eklenir.
            submission.student_reply(comment or "Sonuç işime yaramadı.")  # yazışma metni Türkçe saklanır
    if answer == Feedback.YES:
        messages.success(request, _("Teşekkürler! Değerlendirmen Birliğe iletildi."))
    else:
        messages.success(request, _("Teşekkürler. Birlik değerlendirmeni görecek ve gerekirse paylaşımı yeniden açacak."))
    return redirect("submissions:detail", pk=pk)


@login_required
@require_POST
def withdraw(request, pk):
    submission = get_object_or_404(Submission.objects.mine(request.user), pk=pk)
    if submission.can_withdraw:
        submission.record(Status.WITHDRAWN)
        messages.success(request, _("Paylaşımın geri çekildi."))
    else:
        messages.error(request, _("Birlik incelemeye başladığı için bu paylaşım artık geri çekilemez."))
    return redirect("submissions:detail", pk=pk)


@login_required
@require_POST
def delete(request, pk):
    """Öğrenci kendi paylaşımını tamamen siler: içerik, fotoğraf ve yazışma kalmaz."""
    submission = get_object_or_404(Submission.objects.mine(request.user), pk=pk)
    if not submission.can_delete:
        messages.error(request, _("Birlik bu paylaşımı gizlediği için silinemez."))
        return redirect("submissions:detail", pk=pk)
    photo = submission.photo.name if submission.photo else None
    storage = submission.photo.storage if submission.photo else None
    with transaction.atomic():
        SubmissionDeletion.objects.create(user=request.user, kind=submission.kind, submitted_at=submission.created_at)
        submission.delete()
        if photo:
            transaction.on_commit(lambda: _remove_file(storage, photo))
    messages.success(request, _("Paylaşımın silindi."))
    return redirect("submissions:list")


def _remove_file(storage, name):
    try:
        storage.delete(name)
    except OSError:
        logger.warning("Silinen paylaşımın fotoğrafı kaldırılamadı: %s", name)


@login_required
def photo(request, pk):
    """Fotoğraflar herkese açık bir adresten sunulmaz; yalnızca paylaşımın sahibi ve Birlik açabilir."""
    submission = get_object_or_404(Submission.objects.visible_to(request.user), pk=pk)
    if not submission.photo:
        raise Http404
    content_type = mimetypes.guess_type(submission.photo.name)[0] or "application/octet-stream"
    response = FileResponse(submission.photo.open("rb"), content_type=content_type)
    response["Cache-Control"] = "private, max-age=3600"
    return response
