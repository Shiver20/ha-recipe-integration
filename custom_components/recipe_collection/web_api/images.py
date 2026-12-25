"""
HTTP views to upload, delete and show the photo of a recipe.

An <img> element cannot send a login, so recipes carry signed addresses that work for one session and a limited time.
"""

from datetime import timedelta
from http import HTTPStatus
from typing import TYPE_CHECKING, Any

from aiohttp import web
from aiohttp.hdrs import CACHE_CONTROL

from custom_components.recipe_collection.const import DOMAIN
from custom_components.recipe_collection.storage import (
    ImageError,
    RecipeCollectionStorage,
    RecipeNotFoundError,
    RecipeNotSavedError,
)
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant, callback

if TYPE_CHECKING:
    from custom_components.recipe_collection.data import RecipeCollectionConfigEntry
    from custom_components.recipe_collection.logic import Recipe

IMAGE_URL = f"/api/{DOMAIN}/images"
SIGNATURE_LIFETIME = timedelta(hours=24)


@callback
def async_present(hass: HomeAssistant, recipe: Recipe) -> dict[str, Any]:
    """Return a recipe for the page: its fields and, if it has a photo, `bild_urls` with the address of each size."""
    data = recipe.as_dict()
    if recipe.bild:
        data["bild_urls"] = {
            size: async_sign_path(hass, f"{IMAGE_URL}/{recipe.bild}/{size}", SIGNATURE_LIFETIME)
            for size in ("tile", "full")
        }
    return data


def _storage(request: web.Request) -> RecipeCollectionStorage:
    """Return the recipes, or answer 404 while the integration is not set up."""
    entries: list[RecipeCollectionConfigEntry] = request.app[KEY_HASS].config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        raise web.HTTPNotFound
    return entries[0].runtime_data


class RecipeImageView(HomeAssistantView):
    """Show a photo to signed-in users."""

    url = IMAGE_URL + "/{image_id:[0-9A-Z]{26}}/{size:tile|full}"
    name = f"api:{DOMAIN}:image"

    async def get(self, request: web.Request, image_id: str, size: str) -> web.FileResponse:
        """Send the file; it never changes, because a new photo gets a new ID."""
        path = _storage(request).images.path(image_id, size)
        return web.FileResponse(path, headers={CACHE_CONTROL: "private, max-age=31536000, immutable"})


class RecipePhotoView(HomeAssistantView):
    """Set or remove the photo of a recipe; the request body is the image file itself."""

    url = f"/api/{DOMAIN}/recipes/{{recipe_id}}/photo"
    name = f"api:{DOMAIN}:photo"

    async def post(self, request: web.Request, recipe_id: str) -> web.Response:
        """Replace the photo and return the recipe."""
        return await self._change(request, recipe_id, await request.read())

    async def delete(self, request: web.Request, recipe_id: str) -> web.Response:
        """Remove the photo and return the recipe."""
        return await self._change(request, recipe_id, None)

    async def _change(self, request: web.Request, recipe_id: str, data: bytes | None) -> web.Response:
        try:
            recipe = await _storage(request).async_set_image(recipe_id, data)
        except RecipeNotFoundError as err:
            return self.json_message(str(err), HTTPStatus.NOT_FOUND, err.translation_key)
        except ImageError as err:
            return self.json_message(str(err), HTTPStatus.BAD_REQUEST, err.translation_key)
        except RecipeNotSavedError as err:
            return self.json_message(str(err), HTTPStatus.INTERNAL_SERVER_ERROR, err.translation_key)
        return self.json(async_present(request.app[KEY_HASS], recipe))


VIEWS = (RecipeImageView, RecipePhotoView)
