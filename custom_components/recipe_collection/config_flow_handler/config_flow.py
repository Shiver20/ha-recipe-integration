"""Config flow for recipe_collection."""

from typing import Any

from custom_components.recipe_collection.config_flow_handler.options_flow import RecipeCollectionOptionsFlow
from custom_components.recipe_collection.const import DOMAIN
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.loader import async_get_loaded_integration


class RecipeCollectionConfigFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the config flow; the manifest limits the integration to one entry."""

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> RecipeCollectionOptionsFlow:
        """Return the options flow."""
        return RecipeCollectionOptionsFlow()

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Ask for confirmation, since there is nothing to configure.

        Returns:
            The form, or the created config entry.

        """
        if user_input is None:
            return self.async_show_form(step_id="user")

        integration = async_get_loaded_integration(self.hass, DOMAIN)
        return self.async_create_entry(title=integration.name, data={})


__all__ = ["RecipeCollectionConfigFlowHandler"]
