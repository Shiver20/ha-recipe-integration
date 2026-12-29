"""Tests for turning a photo into the files Home Assistant keeps."""

from io import BytesIO

from PIL import ExifTags, Image
from PIL.JpegImagePlugin import JpegImageFile
import pytest

from custom_components.recipe_collection.storage.images import MAX_PIXELS, MAX_PIXELS_UNREDUCED, ImageError, shrink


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


def test_a_picture_with_a_palette_keeps_its_colors() -> None:
    """Such a PNG stores numbers of colors, and one of them can stand for nothing at all."""
    picture = Image.new("P", (3000, 1000), 0)
    picture.putpalette([0, 0, 0, 255, 0, 0])
    picture.paste(1, (0, 0, 1500, 1000))
    photo = BytesIO()
    picture.save(photo, "PNG", transparency=0)

    tile = _open(shrink(photo.getvalue())["tile"])

    assert tile.size == (480, 160)
    red, green, blue = tile.getpixel((100, 80))
    assert red > 250
    assert max(green, blue) < 5
    assert tile.getpixel((400, 80)) == (255, 255, 255)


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


@pytest.mark.parametrize("size", [(8000, 6000), (6000, 8000)], ids=["landscape", "portrait"])
def test_a_large_photo_is_not_unpacked_in_full(monkeypatch: pytest.MonkeyPatch, size: tuple[int, int]) -> None:
    """At full size, a photo of 48 megapixels takes about 200 MB, and more for every copy."""
    photo = BytesIO()
    Image.new("RGB", size, "red").save(photo, "JPEG")
    unpacked = []
    prepare = JpegImageFile.load_prepare

    def load_prepare(image: JpegImageFile) -> None:
        unpacked.append(image.width * image.height)
        prepare(image)

    monkeypatch.setattr(JpegImageFile, "load_prepare", load_prepare)

    assert _open(shrink(photo.getvalue())["full"]).size == (size[0] // 5, size[1] // 5)
    assert unpacked == [12_000_000]


def test_a_very_narrow_picture_works() -> None:
    """The short side must not shrink to nothing."""
    photo = BytesIO()
    Image.new("RGB", (20_000, 1)).save(photo, "JPEG")
    assert _open(shrink(photo.getvalue())["full"]).size == (1600, 1)


@pytest.mark.parametrize(
    ("file_format", "mode", "limit"),
    [("JPEG", "L", MAX_PIXELS), ("PNG", "1", MAX_PIXELS_UNREDUCED), ("WEBP", "RGB", MAX_PIXELS_UNREDUCED)],
)
def test_a_picture_that_would_fill_the_memory_is_refused(file_format: str, mode: str, limit: int) -> None:
    """A tiny file can unpack into gigabytes."""
    photo = BytesIO()
    Image.new(mode, (10_000, limit // 10_000 + 1)).save(photo, file_format)
    with pytest.raises(ImageError) as caught:
        shrink(photo.getvalue())
    assert caught.value.translation_key == "image_too_large"
