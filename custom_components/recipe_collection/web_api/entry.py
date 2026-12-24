"""Access to the config entry for WebSocket commands."""

from typing import TYPE_CHECKING, Any

from custom_components.recipe_collection.const import DOMAIN
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

if TYPE_CHECKING:
    from custom_components.recipe_collection.data import RecipeCollectionConfigEntry


@callback
def async_get_entry(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> RecipeCollectionConfigEntry | None:
    """
    Look up the loaded config entry, and answer the command with an error when there is none.

    Returns:
        The config entry, or None once the error is sent.

    """
    entries: list[RecipeCollectionConfigEntry] = hass.config_entries.async_loaded_entries(DOMAIN)
    if entries:
        return entries[0]
    connection.send_error(
        msg["id"],
        websocket_api.ERR_NOT_FOUND,
        "Recipe Collection is not set up",
        translation_domain=DOMAIN,
        translation_key="not_set_up",
    )
    return None
