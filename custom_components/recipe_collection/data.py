"""Runtime data types for recipe_collection."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry

    from .storage import RecipeCollectionStorage


type RecipeCollectionConfigEntry = ConfigEntry[RecipeCollectionStorage]
