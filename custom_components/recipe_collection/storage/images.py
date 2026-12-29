"""The photos of the recipes, as small files outside of /config/www, which anyone could read without a login."""

from io import BytesIO
import logging
from pathlib import Path
from typing import TYPE_CHECKING

from PIL import Image, ImageOps

from custom_components.recipe_collection.const import DOMAIN
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util.ulid import ulid_now

if TYPE_CHECKING:
    from PIL.ImageFile import ImageFile

    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

FORMATS = ("JPEG", "PNG", "WEBP")
MAX_PIXELS = 50_000_000
# Only a JPEG can be decoded at a reduced size; these take their full size in memory, WebP several times over.
MAX_PIXELS_UNREDUCED = 25_000_000
UNREDUCED_FORMATS = ("PNG", "WEBP")
QUALITY = 82
SIZES = {"full": 1600, "tile": 480}


class ImageError(HomeAssistantError):
    """A photo cannot be used; the translation key says why."""

    def __init__(self, translation_key: str) -> None:
        """Choose the message."""
        super().__init__(translation_domain=DOMAIN, translation_key=translation_key)


def _reduce(source: ImageFile, edge: int) -> Image.Image:
    """Return the photo upright and within a square, without unpacking more of it than needed."""
    # Pillow would pick the scale by the shorter side, and read most landscape photos in full.
    factor = 2 * edge / max(source.size)
    source.draft(None, (max(1, int(source.width * factor)), max(1, int(source.height * factor))))
    image: Image.Image = source
    if source.mode in ("1", "P"):
        image = source.convert("RGBA" if source.has_transparency_data else "RGB")
    image.thumbnail((edge, edge))
    return ImageOps.exif_transpose(image).convert("RGBA")


def shrink(data: bytes) -> dict[str, bytes]:
    """
    Turn a photo into one JPEG per size.

    Only the pixels are copied, so the place where the photo was taken and other metadata stay behind.

    Returns:
        The JPEG files by the name of their size.

    Raises:
        ImageError: If this is no photo that can be read.

    """
    try:
        with Image.open(BytesIO(data), formats=FORMATS) as source:
            limit = MAX_PIXELS_UNREDUCED if source.format in UNREDUCED_FORMATS else MAX_PIXELS
            if source.width * source.height > limit:
                raise ImageError("image_too_large")
            image = _reduce(source, max(SIZES.values()))
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as err:
        raise ImageError("image_invalid") from err

    files = {}
    for name, edge in SIZES.items():
        image.thumbnail((edge, edge))
        clean = Image.new("RGB", image.size, "white")
        clean.paste(image, mask=image)
        buffer = BytesIO()
        clean.save(buffer, "JPEG", quality=QUALITY, optimize=True)
        files[name] = buffer.getvalue()
    return files


class RecipeCollectionImages:
    """Write, find and delete the image files."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Remember the folder; the first photo creates it."""
        self._hass = hass
        self._folder = Path(hass.config.path(DOMAIN, "images"))

    def path(self, image_id: str, size: str) -> Path:
        """Return where the file of a photo in one size is."""
        return self._folder / f"{image_id}_{size}.jpg"

    async def async_add(self, data: bytes) -> str:
        """
        Store a photo.

        Returns:
            Its new ID, which never stands for another photo.

        Raises:
            ImageError: If the photo cannot be read or written.

        """
        image_id = ulid_now()
        await self._hass.async_add_executor_job(self._write, image_id, data)
        return image_id

    async def async_delete(self, image_id: str) -> None:
        """Delete a photo; a file that resists is logged, because nothing refers to it anymore."""
        await self._hass.async_add_executor_job(self._delete, image_id)

    def _write(self, image_id: str, data: bytes) -> None:
        files = shrink(data)
        try:
            self._folder.mkdir(parents=True, exist_ok=True)
            for size, content in files.items():
                self.path(image_id, size).write_bytes(content)
        except OSError as err:
            self._delete(image_id)
            raise ImageError("image_not_saved") from err

    def _delete(self, image_id: str) -> None:
        for size in SIZES:
            try:
                self.path(image_id, size).unlink(missing_ok=True)
            except OSError as err:
                _LOGGER.warning("Could not delete an image file: %s", err)
