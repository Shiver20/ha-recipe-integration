"""
Diagnostics support for recipe_collection.

https://contributors.home-assistant.io/core/integrations/diagnostics/
"""

from typing import TYPE_CHECKING, Any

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
        The entry's version and how many recipes it holds, never their content.

    """
    return {
        "entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
        },
        "recipe_count": len(entry.runtime_data.recipes),
    }
