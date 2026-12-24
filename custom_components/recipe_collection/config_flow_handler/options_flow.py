"""Options flow for recipe_collection."""

from typing import Any

from custom_components.recipe_collection.config_flow_handler.schemas import OPTIONS_SCHEMA
from homeassistant import config_entries


class RecipeCollectionOptionsFlow(config_entries.OptionsFlow):
    """Let the user choose the shopping list; the page reads the choice on every use, so no reload is needed."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """
        Ask for the options.

        Returns:
            The form, or the stored options.

        """
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(OPTIONS_SCHEMA, self.config_entry.options),
        )


__all__ = ["RecipeCollectionOptionsFlow"]
