"""Yüklenen fotoğrafların doğrulanması ve temizlenmesi."""
import io

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils.translation import gettext as _
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_SIDE = 2400
FORMATS = {"JPEG": "jpg", "PNG": "png"}


def clean_photo(uploaded):
    """Fotoğrafı doğrular ve yeniden kaydeder.

    Yeniden kaydetme; konum (GPS), cihaz ve tarih gibi tüm meta verileri siler,
    yönü düzeltir ve çok büyük fotoğrafları küçültür. Dönen dosya, özgün
    dosyanın yerine saklanır.
    """
    if uploaded.size > MAX_BYTES:
        raise ValidationError(_("Fotoğraf en fazla 5 MB olabilir."))
    try:
        probe = Image.open(uploaded)
        probe.verify()
        uploaded.seek(0)
        image = Image.open(uploaded)
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ValidationError(_("Bu dosya bir fotoğraf değil ya da bozuk. JPG ya da PNG yükle."))
    if image.format not in FORMATS:
        raise ValidationError(_("Yalnızca JPG ve PNG fotoğraflar yüklenebilir."))
    if image.width * image.height > MAX_PIXELS:
        raise ValidationError(_("Fotoğrafın çözünürlüğü çok yüksek."))

    fmt = image.format
    image = ImageOps.exif_transpose(image)
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    if fmt == "JPEG":
        image.convert("RGB").save(out, "JPEG", quality=85, optimize=True)
    else:
        if image.mode not in ("RGB", "RGBA", "L", "LA", "P"):
            image = image.convert("RGBA")
        image.save(out, "PNG", optimize=True)
    return ContentFile(out.getvalue(), name=f"foto.{FORMATS[fmt]}")
