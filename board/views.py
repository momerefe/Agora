import calendar
from collections import defaultdict
from datetime import date, datetime, time, timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .models import Announcement, Event


def _aware(d):
    return timezone.make_aware(datetime.combine(d, time.min))


def _parse_month(value, today):
    """?ay=2026-12 → (2026, 12). Geçersizse bu ay."""
    try:
        y, m = (int(x) for x in (value or "").split("-"))
        if 2000 <= y <= 2100 and 1 <= m <= 12:
            return y, m
    except ValueError:
        pass
    return today.year, today.month


@login_required
def announcements(request):
    show_archive = request.GET.get("arsiv") == "1"
    mine = Announcement.objects.for_user(request.user)
    items = mine.archived() if show_archive else mine.current()
    return render(
        request,
        "board/announcements.html",
        {
            "items": items.select_related("event"),
            "show_archive": show_archive,
            "current_count": mine.current().count(),
            "archive_count": mine.archived().count(),
        },
    )


@login_required
def calendar_view(request):
    today = timezone.localdate()
    year, month = _parse_month(request.GET.get("ay"), today)
    weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)

    events = Event.objects.in_range(_aware(weeks[0][0]), _aware(weeks[-1][-1] + timedelta(days=1)))
    by_day = defaultdict(list)
    for event in events:
        by_day[timezone.localdate(event.starts_at)].append(event)

    grid = [
        [{"date": d, "in_month": d.month == month, "is_today": d == today, "events": by_day.get(d, [])} for d in week]
        for week in weeks
    ]
    first = date(year, month, 1)
    prev_month = (first - timedelta(days=1)).replace(day=1)
    next_month = (first + timedelta(days=32)).replace(day=1)
    return render(
        request,
        "board/calendar.html",
        {
            "grid": grid,
            "weekdays": weeks[0],
            "month": first,
            "prev": f"{prev_month:%Y-%m}",
            "next": f"{next_month:%Y-%m}",
            "is_current_month": (year, month) == (today.year, today.month),
            "month_events": [e for e in events if timezone.localdate(e.starts_at).month == month],
            "upcoming": Event.objects.upcoming()[:8],
            "tbd": Event.objects.date_tbd(),
        },
    )


@login_required
def event_detail(request, pk):
    event = get_object_or_404(Event.objects.select_related("source_submission"), pk=pk)
    source = event.source_submission
    return render(
        request,
        "board/event_detail.html",
        {
            "event": event,
            "announcements": event.announcements.for_user(request.user).current(),
            # Öneriyi gönderen öğrenci kendi paylaşımına gidebilir; başkalarına kim olduğu söylenmez.
            "own_idea": source if source and source.author_id == request.user.id else None,
        },
    )
