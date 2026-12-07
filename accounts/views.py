from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import ProfileForm


@login_required
def profile(request):
    """Hesabım: ad soyad, sınıf; şifre değiştirme bağlantısı."""
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.grade_confirmed_at = timezone.localdate()
        user.save(update_fields=["full_name", "grade", "grade_confirmed_at"])
        messages.success(request, _("Bilgilerin kaydedildi."))
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form})


@login_required
@require_POST
def confirm_grade(request):
    """Yeni dönem hatırlatmasında "Evet, doğru" düğmesi."""
    request.user.grade_confirmed_at = timezone.localdate()
    request.user.save(update_fields=["grade_confirmed_at"])
    messages.success(request, _("Teşekkürler, sınıfın onaylandı."))
    nxt = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        nxt = "core:home"
    return redirect(nxt)
