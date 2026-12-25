"""Tests for keeping recipes on disk."""

from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, async_test_home_assistant
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.recipe_collection.storage import RecipeCollectionStorage, RecipeNotSavedError
from homeassistant.core import HomeAssistant
from homeassistant.util.file import WriteError

CAKE: dict[str, Any] = {"titel": "Käsekuchen", "zutaten": [{"originaltext": "4 Eier", "menge": 4.0, "name": "Eier"}]}


@pytest.mark.integration
async def test_recipes_survive_a_restart(tmp_path: Path) -> None:
    """
    A second Home Assistant reads from disk what the first one saved.

    The hass fixture replaces the disk with a dictionary, so this test starts its own instances.
    """
    async with async_test_home_assistant(config_dir=str(tmp_path)) as hass:
        storage = RecipeCollectionStorage(hass)
        await storage.async_load()
        kept = await storage.async_create(CAKE)
        deleted = await storage.async_create({"titel": "Weg damit"})
        kept = await storage.async_update(kept.id, {"portionen": 12})
        await storage.async_delete(deleted.id)
        await hass.async_stop(force=True)

    async with async_test_home_assistant(config_dir=str(tmp_path)) as hass:
        storage = RecipeCollectionStorage(hass)
        await storage.async_load()
        assert storage.recipes == [kept]
        await hass.async_stop(force=True)


async def test_a_change_is_saved_before_the_command_answers(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    hass_ws_client: WebSocketGenerator,
    init_integration: MockConfigEntry,
) -> None:
    """Nothing waits for a delayed write, and a reload reads the same recipes again."""
    client = await hass_ws_client()
    await client.send_json_auto_id({"type": "recipe_collection/recipes/create", "recipe": CAKE})
    created = (await client.receive_json())["result"]

    assert hass_storage["recipe_collection.recipes"]["data"] == {"recipes": [created]}

    await hass.config_entries.async_reload(init_integration.entry_id)
    await client.send_json_auto_id({"type": "recipe_collection/recipes/list"})
    assert (await client.receive_json())["result"] == [created]


@pytest.mark.parametrize("error", [WriteError("disk full"), OSError("read-only")])
async def test_a_change_that_cannot_be_written_does_not_happen(tmp_path: Path, error: Exception) -> None:
    """Home Assistant only logs a failed write, so without a check the change would be lost at the next restart."""
    async with async_test_home_assistant(config_dir=str(tmp_path)) as hass:
        storage = RecipeCollectionStorage(hass)
        await storage.async_load()
        cake = await storage.async_create(CAKE)

        with patch("homeassistant.helpers.storage.write_utf8_file_atomic", side_effect=error):
            for change in (
                storage.async_create({"titel": "Neu"}),
                storage.async_update(cake.id, {"titel": "Anders"}),
                storage.async_delete(cake.id),
            ):
                with pytest.raises(RecipeNotSavedError):
                    await change
        assert storage.recipes == [cake]

        changed = await storage.async_update(cake.id, {"titel": "Anders"})
        assert storage.recipes == [changed]
        await hass.async_stop(force=True)
