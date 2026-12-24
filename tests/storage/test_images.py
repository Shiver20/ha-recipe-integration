"""Tests for turning a photo into the files Home Assistant keeps."""

from io import BytesIO

from PIL import ExifTags, Image
import pytest

from custom_components.recipe_collection.storage.images import MAX_PIXELS, ImageError, shrink


def _open(data: bytes) -> Image.Image:
    return Image.open(BytesIO(data))


def test_a_phone_photo_is_upright_small_and_without_metadata() -> None:
    """The camera stores a portrait lying down, with a note to turn it, its place and its model."""
    exif = Image.Exif()
    exif[ExifTags.Base.Orientation] = 6
    exif[ExifTags.Base.Make] = "SecretCamera"
    exif.get_ifd(ExifTags.IFD.GPSInfo)[ExifTags.GPS.GPSLatitudeRef] = "N"
    photo = BytesIO()
    Image.new("RGB", (4000, 3000), "red").save(photo, "JPEG", exif=exif, comment=b"SecretComment")

    files = {size: _open(data) for size, data in shrink(photo.getvalue()).items()}

    assert {size: image.size for size, image in files.items()} == {"tile": (360, 480), "full": (1200, 1600)}
    for data in shrink(photo.getvalue()).values():
        assert b"Secret" not in data
        assert not _open(data).getexif()


def test_a_small_picture_is_not_blown_up() -> None:
    """A picture below the limits keeps its size."""
    photo = BytesIO()
    Image.new("RGB", (100, 50)).save(photo, "WEBP")
    assert {_open(data).size for data in shrink(photo.getvalue()).values()} == {(100, 50)}


def test_transparency_becomes_white() -> None:
    """JPEG has no transparency, and black would look broken."""
    photo = BytesIO()
    Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(photo, "PNG")
    assert _open(shrink(photo.getvalue())["tile"]).getpixel((5, 5)) == (255, 255, 255)


def test_unreadable_files_are_refused() -> None:
    """Neither text, a cut-off photo, nor a format nobody asked for gets through."""
    photo = BytesIO()
    Image.effect_noise((500, 500), 50).save(photo, "JPEG")
    gif = BytesIO()
    Image.new("P", (10, 10)).save(gif, "GIF")
    for data in (b"", b"<svg></svg>", photo.getvalue()[:2000], gif.getvalue()):
        with pytest.raises(ImageError) as caught:
            shrink(data)
        assert caught.value.translation_key == "image_invalid"


def test_a_picture_that_would_fill_the_memory_is_refused() -> None:
    """A tiny file can unpack into gigabytes."""
    photo = BytesIO()
    Image.new("1", (10_000, MAX_PIXELS // 10_000 + 1)).save(photo, "PNG")
    with pytest.raises(ImageError) as caught:
        shrink(photo.getvalue())
    assert caught.value.translation_key == "image_too_large"
