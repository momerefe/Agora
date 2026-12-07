import mimetypes

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import SubmissionForm
from .models import KIND_INFO, Kind, Restriction, Status, Submission


def remaining_today(user):
    used = Submission.objects.created_today_by(user).count()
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


@login_required
def detail(request, pk):
    submission = get_object_or_404(Submission.objects.mine(request.user).select_related("topic"), pk=pk)
    return render(
        request,
        "submissions/detail.html",
        {
            "s": submission,
            "steps": submission.progress_steps(),
            "timeline": list(submission.updates.all().order_by("-created_at", "-pk")),
            "events": list(submission.events.all()),
        },
    )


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
def photo(request, pk):
    """Fotoğraflar herkese açık bir adresten sunulmaz; yalnızca paylaşımın sahibi ve Birlik açabilir."""
    submission = get_object_or_404(Submission.objects.visible_to(request.user), pk=pk)
    if not submission.photo:
        raise Http404
    content_type = mimetypes.guess_type(submission.photo.name)[0] or "application/octet-stream"
    response = FileResponse(submission.photo.open("rb"), content_type=content_type)
    response["Cache-Control"] = "private, max-age=3600"
    return response
