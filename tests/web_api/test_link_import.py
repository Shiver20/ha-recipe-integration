"""Tests for the import command, with the download replaced by a page from disk."""

from base64 import b64decode
from collections.abc import Generator
from io import BytesIO
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

from PIL import Image
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import MockHAClientWebSocket, WebSocketGenerator

from custom_components.recipe_collection.api import PageError
from homeassistant.core import HomeAssistant

PAGE = (Path(__file__).parent.parent / "fixtures" / "chefkoch.html").read_text(encoding="utf-8")
URL = "https://www.chefkoch.de/rezepte/1/Testpfannkuchen.html"
CLIENT = "custom_components.recipe_collection.api.client.RecipePageClient"


@pytest.fixture
def get_page() -> Generator[AsyncMock]:
    """Replace the download of the page."""
    with patch(f"{CLIENT}.async_get_page", return_value=(URL, PAGE)) as mock:
        yield mock


@pytest.fixture
def get_image() -> Generator[AsyncMock]:
    """Replace the download of the picture."""
    photo = BytesIO()
    Image.new("RGB", (2000, 1000), "red").save(photo, "PNG")
    with patch(f"{CLIENT}.async_get_image", return_value=photo.getvalue()) as mock:
        yield mock


async def _import(client: MockHAClientWebSocket, url: str = URL) -> dict[str, Any]:
    await client.send_json_auto_id({"type": "recipe_collection/import", "url": url})
    return await client.receive_json()


@pytest.mark.usefixtures("get_page", "get_image", "init_integration")
async def test_import_is_a_draft_that_can_be_stored(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator, hass_read_only_access_token: str
) -> None:
    """Every user gets the recipe with its picture, nothing is stored yet, and the fields fit the create command."""
    client = await hass_ws_client(hass, hass_read_only_access_token)

    result = (await _import(client))["result"]

    assert result["recipe"]["titel"] == "Testpfannkuchen & Kompott"
    assert result["image_failed"] is False
    image = Image.open(BytesIO(b64decode(result["image"])))
    assert (image.format, image.size) == ("JPEG", (1600, 800))

    await client.send_json_auto_id({"type": "recipe_collection/recipes/list"})
    assert (await client.receive_json())["result"] == []
    await client.send_json_auto_id({"type": "recipe_collection/recipes/create", "recipe": result["recipe"]})
    assert (await client.receive_json())["success"]


@pytest.mark.usefixtures("get_page", "init_integration")
@pytest.mark.parametrize("image", [{"side_effect": PageError("refused")}, {"return_value": b"no picture"}])
async def test_a_missing_picture_does_not_stop_the_recipe(
    hass_ws_client: WebSocketGenerator, get_image: AsyncMock, image: dict[str, Any]
) -> None:
    """The recipe arrives, and the page can say that the picture did not."""
    get_image.configure_mock(return_value=None, side_effect=None)
    get_image.configure_mock(**image)
    result = (await _import(await hass_ws_client()))["result"]
    assert result["recipe"]["titel"]
    assert (result["image"], result["image_failed"]) == (None, True)


@pytest.mark.usefixtures("init_integration")
async def test_every_failure_has_its_own_message(
    hass_ws_client: WebSocketGenerator, get_page: AsyncMock, init_integration: MockConfigEntry
) -> None:
    """The page translates the key, so each reason needs one."""
    client = await hass_ws_client()
    for reason in ("blocked", "invalid_url", "not_found", "refused", "too_large", "unreachable"):
        get_page.side_effect = PageError(reason)
        error = (await _import(client))["error"]
        assert error["translation_key"] == f"import_{reason}"
        assert error["message"] != error["translation_key"], "missing in en.json"

    get_page.side_effect = None
    get_page.return_value = (URL, "<html></html>")
    assert (await _import(client))["error"]["translation_key"] == "import_no_recipe"
    assert (await _import(client, "file:///etc/passwd"))["error"]["code"] == "invalid_format"


@pytest.mark.usefixtures("get_image", "init_integration")
async def test_the_original_recipe_is_downloaded(hass_ws_client: WebSocketGenerator, get_page: AsyncMock) -> None:
    """A link with portions leads to the page without them, also when a redirect adds them."""
    client = await hass_ws_client()
    await _import(client, f"{URL}?portionen=8")
    assert [call.args[0] for call in get_page.await_args_list] == [URL]

    get_page.reset_mock()
    get_page.side_effect = [(f"{URL}?portionen=8", PAGE), (URL, PAGE)]
    assert (await _import(client, "https://example.com/short"))["success"]
    assert [call.args[0] for call in get_page.await_args_list] == ["https://example.com/short", URL]
