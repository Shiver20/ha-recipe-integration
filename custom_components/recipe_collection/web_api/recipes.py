"""
WebSocket commands to list, read, create, update and delete recipes.

Every signed-in user may call them. Fields the integration owns, such as the ID, the timestamps and the image, are
not part of the schemas, so a client cannot set them.
"""

from collections.abc import Awaitable, Callable
from functools import wraps
from typing import TYPE_CHECKING, Any

import probatio

from custom_components.recipe_collection.const import DOMAIN
from custom_components.recipe_collection.storage import RecipeCollectionStorage, RecipeNotFoundError
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
import homeassistant.helpers.config_validation as cv

if TYPE_CHECKING:
    from custom_components.recipe_collection.data import RecipeCollectionConfigEntry

type RecipeCommand = Callable[[RecipeCollectionStorage, dict[str, Any]], Awaitable[Any]]

NON_EMPTY_TEXT = probatio.All(cv.string, probatio.Strip, probatio.Length(min=1))
POSITIVE_WHOLE_NUMBER = probatio.All(int, probatio.Range(min=1))

INGREDIENT_SCHEMA = probatio.Schema(
    {
        probatio.Required("originaltext"): NON_EMPTY_TEXT,
        probatio.Optional("menge"): probatio.Maybe(probatio.All(probatio.Coerce(float), probatio.Range(min=0))),
        probatio.Optional("einheit"): probatio.Maybe(cv.string),
        probatio.Optional("name"): probatio.Maybe(cv.string),
    }
)

OPTIONAL_FIELDS = {
    probatio.Optional("beschreibung"): cv.string,
    probatio.Optional("portionen"): probatio.Maybe(POSITIVE_WHOLE_NUMBER),
    probatio.Optional("zeit_minuten"): probatio.Maybe(POSITIVE_WHOLE_NUMBER),
    probatio.Optional("zutaten"): [INGREDIENT_SCHEMA],
    probatio.Optional("schritte"): [NON_EMPTY_TEXT],
    probatio.Optional("quelle_url"): probatio.Maybe(cv.url),
    probatio.Optional("tags"): [NON_EMPTY_TEXT],
}
CREATE_SCHEMA = probatio.Schema({probatio.Required("titel"): NON_EMPTY_TEXT, **OPTIONAL_FIELDS})
UPDATE_SCHEMA = probatio.Schema({probatio.Optional("titel"): NON_EMPTY_TEXT, **OPTIONAL_FIELDS})


def _recipe_command(func: RecipeCommand) -> websocket_api.AsyncWebSocketCommandHandler:
    """
    Hand a command the recipes and send its return value, or the error, to the client.

    Returns:
        A handler with the signature the WebSocket API expects.

    """

    @wraps(func)
    async def handler(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict[str, Any],
    ) -> None:
        entries: list[RecipeCollectionConfigEntry] = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            connection.send_error(
                msg["id"],
                websocket_api.ERR_NOT_FOUND,
                "Recipe Collection is not set up",
                translation_domain=DOMAIN,
                translation_key="not_set_up",
            )
            return

        try:
            result = await func(entries[0].runtime_data, msg)
        except RecipeNotFoundError as err:
            connection.send_error(
                msg["id"],
                websocket_api.ERR_NOT_FOUND,
                str(err),
                translation_domain=err.translation_domain,
                translation_key=err.translation_key,
                translation_placeholders=err.translation_placeholders,
            )
        else:
            connection.send_result(msg["id"], result)

    return handler


@websocket_api.websocket_command({probatio.Required("type"): f"{DOMAIN}/recipes/list"})
@websocket_api.async_response
@_recipe_command
async def ws_list_recipes(storage: RecipeCollectionStorage, msg: dict[str, Any]) -> list[dict[str, Any]]:
    """Return every recipe in full, so that the page can search ingredients too."""
    return [recipe.as_dict() for recipe in storage.recipes]


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/recipes/get",
        probatio.Required("recipe_id"): str,
    }
)
@websocket_api.async_response
@_recipe_command
async def ws_get_recipe(storage: RecipeCollectionStorage, msg: dict[str, Any]) -> dict[str, Any]:
    """Return one recipe."""
    return storage.get(msg["recipe_id"]).as_dict()


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/recipes/create",
        probatio.Required("recipe"): CREATE_SCHEMA,
    }
)
@websocket_api.async_response
@_recipe_command
async def ws_create_recipe(storage: RecipeCollectionStorage, msg: dict[str, Any]) -> dict[str, Any]:
    """Create a recipe and return it."""
    return (await storage.async_create(msg["recipe"])).as_dict()


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/recipes/update",
        probatio.Required("recipe_id"): str,
        probatio.Required("recipe"): UPDATE_SCHEMA,
    }
)
@websocket_api.async_response
@_recipe_command
async def ws_update_recipe(storage: RecipeCollectionStorage, msg: dict[str, Any]) -> dict[str, Any]:
    """Change the given fields of a recipe and return it."""
    return (await storage.async_update(msg["recipe_id"], msg["recipe"])).as_dict()


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/recipes/delete",
        probatio.Required("recipe_id"): str,
    }
)
@websocket_api.async_response
@_recipe_command
async def ws_delete_recipe(storage: RecipeCollectionStorage, msg: dict[str, Any]) -> None:
    """Delete a recipe."""
    await storage.async_delete(msg["recipe_id"])


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register every recipe command."""
    for command in (ws_list_recipes, ws_get_recipe, ws_create_recipe, ws_update_recipe, ws_delete_recipe):
        websocket_api.async_register_command(hass, command)
