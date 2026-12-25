"""WebSocket command to read a recipe from a link; it stores nothing, the page shows the result in its form."""

from base64 import b64encode
from typing import Any

import probatio

from custom_components.recipe_collection.api import PageError, RecipePageClient
from custom_components.recipe_collection.const import DOMAIN
from custom_components.recipe_collection.logic import NoRecipeError, read_recipe, split_portions
from custom_components.recipe_collection.storage import ImageError, shrink
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import SERVER_SOFTWARE
import homeassistant.helpers.config_validation as cv
from homeassistant.util.ssl import client_context


async def _async_get_image(hass: HomeAssistant, client: RecipePageClient, url: str) -> str | None:
    """Return the picture as a small JPEG in Base64, or None; a recipe without its picture is still worth having."""
    try:
        files = await hass.async_add_executor_job(shrink, await client.async_get_image(url))
    except PageError, ImageError:
        return None
    return b64encode(files["full"]).decode()


async def _async_get_page(client: RecipePageClient, link: str) -> tuple[str, str, int | None]:
    """Return the page of the original recipe, its address, and the portions the link asks for."""
    address, portions = split_portions(link)
    url, html = await client.async_get_page(address)
    # A short link only shows after its redirect that it has portions.
    address, redirected = split_portions(url)
    if address != url:
        url, html = await client.async_get_page(address)
    return html, url, portions or redirected


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/import",
        probatio.Required("url"): probatio.All(cv.string, probatio.Strip, cv.url),
    }
)
@websocket_api.async_response
async def ws_import(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the recipe of a page, its picture, and whether there is one that could not be fetched."""
    client = RecipePageClient(await hass.async_add_executor_job(client_context), SERVER_SOFTWARE)
    try:
        page = await _async_get_page(client, msg["url"])
        draft = await hass.async_add_executor_job(read_recipe, *page)
    except PageError as err:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key=f"import_{err.reason}") from err
    except NoRecipeError as err:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="import_no_recipe") from err

    image = await _async_get_image(hass, client, draft.image_url) if draft.image_url else None
    connection.send_result(
        msg["id"],
        {"recipe": draft.fields, "image": image, "image_failed": bool(draft.image_url) and image is None},
    )


COMMANDS = (ws_import,)
