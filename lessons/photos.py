import io

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from PIL import Image, ImageOps

MAX_BYTES = 2_000_000
MAX_SIDE = 2000
REFUSED = _("Could not save this photo. Choose another JPEG and try again.")


def fresh_jpeg(upload) -> bytes:
    """Return the photo upright and as a new file, so that no metadata remains.

    The reader's browser has made it small, see lesson_detail.html.
    """
    try:
        if upload.size > MAX_BYTES:
            raise ValueError
        photo = Image.open(upload, formats=["JPEG"])  # reads only the header
        if max(photo.size) > MAX_SIDE:
            raise ValueError
        photo.load()
        ImageOps.exif_transpose(photo, in_place=True)
    except Exception:  # Pillow raises many kinds for a damaged file
        raise ValidationError(REFUSED) from None
    page = Image.new("RGB", photo.size)
    page.paste(photo)
    result = io.BytesIO()
    page.save(result, "JPEG", quality=85)
    if result.tell() > MAX_BYTES:
        raise ValidationError(REFUSED)
    return result.getvalue()
