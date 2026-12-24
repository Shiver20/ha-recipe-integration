"""Schema of the options form."""

import probatio

from custom_components.recipe_collection.const import CONF_SHOPPING_LIST
from homeassistant.components.todo import DOMAIN as TODO_DOMAIN
from homeassistant.helpers import selector

OPTIONS_SCHEMA = probatio.Schema(
    {
        probatio.Optional(CONF_SHOPPING_LIST): selector.EntitySelector(
            selector.EntitySelectorConfig(
                filter=selector.EntityWithDeviceFilterSelectorConfig(
                    domain=TODO_DOMAIN,
                    supported_features=["todo.TodoListEntityFeature.CREATE_TODO_ITEM"],
                )
            )
        ),
    }
)
