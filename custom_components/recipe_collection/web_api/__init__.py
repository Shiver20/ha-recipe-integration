"""What the recipe page calls: the WebSocket commands of recipe_collection."""

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from . import recipes, shopping_list


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register every command."""
    for command in (*recipes.COMMANDS, *shopping_list.COMMANDS):
        websocket_api.async_register_command(hass, command)


__all__ = ["async_register_commands"]
