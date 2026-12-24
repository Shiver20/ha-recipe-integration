"""Tests for the diagnostics download."""

from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.diagnostics import get_diagnostics_for_config_entry
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from homeassistant.core import HomeAssistant


async def test_diagnostics_count_recipes_without_their_content(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    hass_ws_client: WebSocketGenerator,
    init_integration: MockConfigEntry,
) -> None:
    """The download says how many recipes there are and nothing about them."""
    client = await hass_ws_client()
    await client.send_json_auto_id({"type": "recipe_collection/recipes/create", "recipe": {"titel": "Omas Geheimnis"}})
    assert (await client.receive_json())["success"]

    diagnostics = await get_diagnostics_for_config_entry(hass, hass_client, init_integration)

    assert diagnostics == {
        "entry": {"version": 1, "minor_version": 1},
        "has_shopping_list": False,
        "recipe_count": 1,
    }
