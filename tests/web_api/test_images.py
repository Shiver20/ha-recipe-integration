"""Tests for the photo of a recipe, from the upload to its deletion."""

from http import HTTPStatus
from io import BytesIO
from pathlib import Path
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from PIL import Image
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from custom_components.recipe_collection.storage import RecipeNotSavedError
from homeassistant.core import HomeAssistant


def _photo(color: str = "red") -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (800, 600), color).save(buffer, "JPEG")
    return buffer.getvalue()


@pytest.fixture(autouse=True)
def images(hass: HomeAssistant, tmp_path: Path) -> Path:
    """Keep the files of each test apart, and return their folder."""
    hass.config.config_dir = str(tmp_path)
    return tmp_path / "recipe_collection" / "images"


@pytest.fixture
async def recipe_id(hass: HomeAssistant, init_integration: MockConfigEntry) -> str:
    """Return the ID of a stored recipe."""
    return (await init_integration.runtime_data.async_create({"titel": "Käsekuchen"})).id


def _url(recipe_id: str) -> str:
    return f"/api/recipe_collection/recipes/{recipe_id}/photo"


async def test_photo_is_shown_replaced_and_deleted_with_its_recipe(
    hass_client: ClientSessionGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    hass_ws_client: WebSocketGenerator,
    hass: HomeAssistant,
    recipe_id: str,
    images: Path,
) -> None:
    """No file outlives the photo it belongs to."""
    client = await hass_client()
    browser = await hass_client_no_auth()

    first = await (await client.post(_url(recipe_id), data=_photo())).json()
    assert len(list(images.iterdir())) == 2
    for size in ("tile", "full"):
        response = await browser.get(first["bild_urls"][size])
        assert response.status == HTTPStatus.OK
        assert response.content_type == "image/jpeg"

    second = await (await client.post(_url(recipe_id), data=_photo("blue"))).json()
    assert second["bild"] != first["bild"]
    assert {path.name.split("_")[0] for path in images.iterdir()} == {second["bild"]}

    websocket = await hass_ws_client()
    await websocket.send_json_auto_id({"type": "recipe_collection/recipes/list"})
    (listed,) = (await websocket.receive_json())["result"]
    assert (await browser.get(listed["bild_urls"]["tile"])).status == HTTPStatus.OK

    await websocket.send_json_auto_id({"type": "recipe_collection/recipes/delete", "recipe_id": recipe_id})
    assert (await websocket.receive_json())["success"]
    assert not list(images.iterdir())


async def test_photo_can_be_removed(hass_client: ClientSessionGenerator, recipe_id: str, images: Path) -> None:
    """The recipe stays, without a photo and without its files."""
    client = await hass_client()
    await client.post(_url(recipe_id), data=_photo())

    recipe = await (await client.delete(_url(recipe_id))).json()

    assert recipe["bild"] is None
    assert "bild_urls" not in recipe
    assert not list(images.iterdir())


async def test_nothing_without_a_login(
    hass_client: ClientSessionGenerator,
    hass_client_no_auth: ClientSessionGenerator,
    recipe_id: str,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Neither the plain address, a signature for another size, nor an expired one opens a photo."""
    client = await hass_client()
    stranger = await hass_client_no_auth()
    urls = (await (await client.post(_url(recipe_id), data=_photo())).json())["bild_urls"]
    plain, signature = urls["full"].split("?")

    assert (await stranger.get(plain)).status == HTTPStatus.UNAUTHORIZED
    assert (await stranger.get(f"{plain.replace('full', 'tile')}?{signature}")).status == HTTPStatus.UNAUTHORIZED
    assert (await stranger.post(_url(recipe_id), data=_photo())).status == HTTPStatus.UNAUTHORIZED
    assert (await stranger.delete(_url(recipe_id))).status == HTTPStatus.UNAUTHORIZED
    freezer.tick(25 * 60 * 60)
    assert (await stranger.get(urls["full"])).status == HTTPStatus.UNAUTHORIZED


async def test_a_bad_file_keeps_the_old_photo(
    hass_client: ClientSessionGenerator, recipe_id: str, images: Path
) -> None:
    """The answer names the reason, and nothing changes."""
    client = await hass_client()
    await client.post(_url(recipe_id), data=_photo())
    before = sorted(images.iterdir())

    response = await client.post(_url(recipe_id), data=b"no photo")
    assert response.status == HTTPStatus.BAD_REQUEST
    assert (await response.json())["code"] == "image_invalid"

    with patch.object(Path, "write_bytes", side_effect=OSError("disk full")):
        response = await client.post(_url(recipe_id), data=_photo())
    assert (await response.json())["code"] == "image_not_saved"
    assert sorted(images.iterdir()) == before


async def test_a_recipe_that_cannot_be_saved_keeps_the_old_photo(
    hass_client: ClientSessionGenerator, init_integration: MockConfigEntry, recipe_id: str, images: Path
) -> None:
    """The old photo is deleted only once the recipe on disk refers to the new one."""
    client = await hass_client()
    await client.post(_url(recipe_id), data=_photo())
    before = sorted(images.iterdir())

    storage: Any = init_integration.runtime_data
    with patch.object(storage, "_async_commit", side_effect=RecipeNotSavedError):
        response = await client.post(_url(recipe_id), data=_photo("blue"))

    assert response.status == HTTPStatus.INTERNAL_SERVER_ERROR
    assert (await response.json())["code"] == "recipe_not_saved"
    assert sorted(images.iterdir()) == before


async def test_recipe_deleted_during_the_upload(
    hass_client: ClientSessionGenerator, init_integration: MockConfigEntry, recipe_id: str, images: Path
) -> None:
    """The files of a photo whose recipe is gone by then do not stay behind."""
    storage: Any = init_integration.runtime_data
    add = storage.images.async_add

    async def add_while_deleting(data: bytes) -> str:
        image_id = await add(data)
        await storage.async_delete(recipe_id)
        return image_id

    client = await hass_client()
    with patch.object(storage.images, "async_add", add_while_deleting):
        response = await client.post(_url(recipe_id), data=_photo())

    assert response.status == HTTPStatus.NOT_FOUND
    assert not list(images.iterdir())


async def test_unknown_addresses(
    hass: HomeAssistant, hass_client: ClientSessionGenerator, init_integration: MockConfigEntry, recipe_id: str
) -> None:
    """Missing recipes, missing photos, made-up names and an unloaded integration are all just not found."""
    client = await hass_client()
    base = "/api/recipe_collection/images"
    assert (await client.post(_url("missing"), data=_photo())).status == HTTPStatus.NOT_FOUND
    for path in (f"{'0' * 26}/tile", f"{'0' * 26}/huge"):
        assert (await client.get(f"{base}/{path}")).status == HTTPStatus.NOT_FOUND

    assert (await client.get(f"{base}/..%2F..%2Fsecrets/tile")).status == HTTPStatus.BAD_REQUEST

    await hass.config_entries.async_unload(init_integration.entry_id)
    assert (await client.post(_url(recipe_id), data=_photo())).status == HTTPStatus.NOT_FOUND
