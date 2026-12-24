"""
Recipe Collection keeps recipes in Home Assistant and offers them to its own page.

For more details about this integration, please refer to:
https://github.com/Shiver20/ha-recipe-integration
"""

from typing import TYPE_CHECKING

import homeassistant.helpers.config_validation as cv

from .const import DOMAIN
from .frontend import async_register_files, async_register_page
from .storage import RecipeCollectionStorage
from .web_api import async_register_commands, async_register_views

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.typing import ConfigType

    from .data import RecipeCollectionConfigEntry

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """
    Register the commands, the views and the page's files, which Home Assistant cannot unregister again.

    Returns:
        True once all are registered.

    """
    async_register_commands(hass)
    async_register_views(hass)
    await async_register_files(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: RecipeCollectionConfigEntry) -> None:
    """Load the stored recipes and show the page."""
    storage = RecipeCollectionStorage(hass)
    await storage.async_load()
    entry.runtime_data = storage
    await async_register_page(hass, entry)


async def async_unload_entry(hass: HomeAssistant, entry: RecipeCollectionConfigEntry) -> None:
    """Unload a config entry; every change is already on disk."""
