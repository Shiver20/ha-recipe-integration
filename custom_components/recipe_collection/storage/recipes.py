"""The recipes in Home Assistant's Store, and which photo belongs to which."""

from typing import TYPE_CHECKING, Any

from custom_components.recipe_collection.const import DOMAIN
from custom_components.recipe_collection.logic import Recipe
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util.ulid import ulid_now

from .images import RecipeCollectionImages

if TYPE_CHECKING:
    from collections.abc import Mapping

    from homeassistant.core import HomeAssistant

STORAGE_KEY = f"{DOMAIN}.recipes"
STORAGE_VERSION = 1


class RecipeNotFoundError(HomeAssistantError):
    """No recipe has the requested ID."""

    def __init__(self, recipe_id: str) -> None:
        """Name the missing recipe in the translated message."""
        super().__init__(
            translation_domain=DOMAIN,
            translation_key="recipe_not_found",
            translation_placeholders={"recipe_id": recipe_id},
        )


class RecipeCollectionStorage:
    """Hold every recipe in memory and write each change to disk at once."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Prepare the store; async_load() reads it."""
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY, atomic_writes=True)
        self._recipes: dict[str, Recipe] = {}
        self.images = RecipeCollectionImages(hass)

    @property
    def recipes(self) -> list[Recipe]:
        """Return every recipe, oldest first."""
        return list(self._recipes.values())

    async def async_load(self) -> None:
        """Read the recipes from disk."""
        if (data := await self._store.async_load()) is not None:
            recipes = [Recipe.from_dict(recipe) for recipe in data["recipes"]]
            self._recipes = {recipe.id: recipe for recipe in recipes}

    def get(self, recipe_id: str) -> Recipe:
        """
        Look up one recipe.

        Returns:
            The recipe with this ID.

        Raises:
            RecipeNotFoundError: If there is none.

        """
        try:
            return self._recipes[recipe_id]
        except KeyError:
            raise RecipeNotFoundError(recipe_id) from None

    async def async_create(self, fields: Mapping[str, Any]) -> Recipe:
        """
        Add a recipe.

        Args:
            fields: The recipe's fields in JSON form, without ID and timestamps.

        Returns:
            The stored recipe.

        """
        now = dt_util.utcnow().isoformat()
        recipe = Recipe.from_dict({**fields, "id": ulid_now(), "erstellt_am": now, "geaendert_am": now})
        self._recipes[recipe.id] = recipe
        await self._async_save()
        return recipe

    async def async_update(self, recipe_id: str, fields: Mapping[str, Any]) -> Recipe:
        """
        Replace the given fields of a recipe and keep the others.

        Args:
            recipe_id: The recipe to change.
            fields: The changed fields in JSON form.

        Returns:
            The stored recipe.

        Raises:
            RecipeNotFoundError: If there is no such recipe.

        """
        now = dt_util.utcnow().isoformat()
        recipe = Recipe.from_dict({**self.get(recipe_id).as_dict(), **fields, "geaendert_am": now})
        self._recipes[recipe_id] = recipe
        await self._async_save()
        return recipe

    async def async_set_image(self, recipe_id: str, data: bytes | None) -> Recipe:
        """
        Replace the photo of a recipe, or remove it.

        Args:
            recipe_id: The recipe to change.
            data: The image file, or None to have no photo.

        Returns:
            The stored recipe.

        Raises:
            RecipeNotFoundError: If there is no such recipe.
            ImageError: If the photo cannot be read or written; the recipe then keeps the one it has.

        """
        self.get(recipe_id)
        image_id = await self.images.async_add(data) if data is not None else None
        try:
            # Looked up again, because another request may have changed the recipe during the conversion.
            old = self.get(recipe_id).bild
            recipe = await self.async_update(recipe_id, {"bild": image_id})
        except RecipeNotFoundError:
            if image_id:
                await self.images.async_delete(image_id)
            raise
        if old:
            await self.images.async_delete(old)
        return recipe

    async def async_delete(self, recipe_id: str) -> None:
        """
        Delete a recipe and its photo.

        Raises:
            RecipeNotFoundError: If there is no such recipe.

        """
        recipe = self.get(recipe_id)
        del self._recipes[recipe_id]
        await self._async_save()
        if recipe.bild:
            await self.images.async_delete(recipe.bild)

    async def _async_save(self) -> None:
        """Write every recipe to disk."""
        await self._store.async_save({"recipes": [recipe.as_dict() for recipe in self._recipes.values()]})
