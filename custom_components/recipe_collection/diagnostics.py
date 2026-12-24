"""
Diagnostics support for recipe_collection.

https://contributors.home-assistant.io/core/integrations/diagnostics/
"""

from typing import TYPE_CHECKING, Any

from .const import CONF_SHOPPING_LIST

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import RecipeCollectionConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: RecipeCollectionConfigEntry,
) -> dict[str, Any]:
    """
    Return diagnostics for a config entry.

    Returns:
        The entry's version and whether a shopping list is chosen and how many recipes there are, never their content.

    """
    return {
        "entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
        },
        "has_shopping_list": CONF_SHOPPING_LIST in entry.options,
        "recipe_count": len(entry.runtime_data.recipes),
    }
