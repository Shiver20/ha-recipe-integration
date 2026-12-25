"""
WebSocket commands to put ingredients on the to-do list chosen in the options.

Items are added in the name of the signed-in user, so Home Assistant applies that user's permissions.
"""

from typing import Any

import probatio

from custom_components.recipe_collection.const import CONF_SHOPPING_LIST, DOMAIN
from homeassistant.components import websocket_api
from homeassistant.components.todo import DOMAIN as TODO_DOMAIN, TodoServices
from homeassistant.components.todo.const import ATTR_ITEM
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State, callback
from homeassistant.exceptions import HomeAssistantError, Unauthorized
import homeassistant.helpers.config_validation as cv

from .entry import async_get_entry

ITEM = probatio.All(cv.string, probatio.Strip, probatio.Length(min=1))


@callback
def _async_get_list(hass: HomeAssistant, options: Any) -> State | None:
    """Return the state of the chosen list, or None when none is chosen or it no longer exists."""
    entity_id = options.get(CONF_SHOPPING_LIST)
    return hass.states.get(entity_id) if entity_id else None


@websocket_api.websocket_command({probatio.Required("type"): f"{DOMAIN}/shopping_list/get"})
@callback
def ws_get_shopping_list(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the name of the chosen list, or null when there is none to add to."""
    if (entry := async_get_entry(hass, connection, msg)) is None:
        return
    todo_list = _async_get_list(hass, entry.options)
    connection.send_result(msg["id"], {"name": todo_list.name if todo_list else None})


@websocket_api.websocket_command(
    {
        probatio.Required("type"): f"{DOMAIN}/shopping_list/add",
        probatio.Required("items"): probatio.All([ITEM], probatio.Length(min=1)),
    }
)
@websocket_api.async_response
async def ws_add_to_shopping_list(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """
    Add items in order, and send how many arrived and what stopped the rest.

    A to-do list takes one item at a time, so a failure can leave the first items on it. The page needs that number
    to not add them twice.
    """
    if (entry := async_get_entry(hass, connection, msg)) is None:
        return
    todo_list = _async_get_list(hass, entry.options)
    # Home Assistant skips an entity that is missing or unavailable without raising.
    if todo_list is None or todo_list.state == STATE_UNAVAILABLE:
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="shopping_list_unavailable")

    added = 0
    error: dict[str, Any] | None = None
    try:
        for item in msg["items"]:
            await hass.services.async_call(
                TODO_DOMAIN,
                TodoServices.ADD_ITEM,
                {ATTR_ENTITY_ID: todo_list.entity_id, ATTR_ITEM: item},
                blocking=True,
                context=connection.context(msg),
            )
            added += 1
    except Unauthorized:
        raise
    except HomeAssistantError as err:
        error = {
            "message": str(err),
            "translation_domain": err.translation_domain,
            "translation_key": err.translation_key,
            "translation_placeholders": err.translation_placeholders,
        }
    connection.send_result(msg["id"], {"added": added, "error": error})


COMMANDS = (ws_get_shopping_list, ws_add_to_shopping_list)
