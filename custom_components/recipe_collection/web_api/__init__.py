"""What the recipe page calls: the WebSocket commands and HTTP views of recipe_collection."""

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from . import images, link_import, recipes, shopping_list


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register every command."""
    for command in (*recipes.COMMANDS, *shopping_list.COMMANDS, *link_import.COMMANDS):
        websocket_api.async_register_command(hass, command)


@callback
def async_register_views(hass: HomeAssistant) -> None:
    """Register every view."""
    for view in images.VIEWS:
        hass.http.register_view(view)


__all__ = ["async_register_commands", "async_register_views"]
