from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import Http404

from accounts.models import UNION_ADMIN_GROUP


def is_union_admin(user):
    return user.is_authenticated and user.groups.filter(name=UNION_ADMIN_GROUP).exists()


def union_admin_required(view):
    """Yalnızca Birlik yöneticileri (duyuru ve etkinlik yönetimi). Diğerleri için 404."""

    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not is_union_admin(request.user):
            raise Http404
        return view(request, *args, **kwargs)

    return wrapped


def union_required(view):
    """Yalnızca Birlik üyeleri ve yöneticileri. Diğerleri için panel yokmuş gibi davranır (404)."""

    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_union_member:
            raise Http404
        return view(request, *args, **kwargs)

    return wrapped
