"""Tests for keeping recipes on disk."""

from pathlib import Path
from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry, async_test_home_assistant
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.recipe_collection.storage import RecipeCollectionStorage
from homeassistant.core import HomeAssistant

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
