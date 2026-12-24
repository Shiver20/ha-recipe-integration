"""Tests for the sidebar entry and the files of the recipe page."""

from http import HTTPStatus

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import ClientSessionGenerator, WebSocketGenerator

from homeassistant.core import HomeAssistant

PAGE = "recipe-collection"


@pytest.mark.parametrize(
    ("language", "title"),
    [("en", "Recipes"), ("de", "Rezepte"), ("de-CH", "Rezepte"), ("fr", "Recipes")],
)
async def test_every_user_sees_the_page_in_the_sidebar(
    hass: HomeAssistant,
    config_entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
    language: str,
    title: str,
) -> None:
    """The page is offered to users without administrator rights, in the configured language."""
    hass.config.language = language
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)

    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json_auto_id({"type": "get_panels"})
    panel = (await client.receive_json())["result"][PAGE]

    assert panel["title"] == title
    assert panel["require_admin"] is False


async def test_page_leaves_and_returns_with_the_entry(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Unloading removes the page, and setting up again brings it back."""
    client = await hass_ws_client()

    async def has_page() -> bool:
        await client.send_json_auto_id({"type": "get_panels"})
        return PAGE in (await client.receive_json())["result"]

    assert await has_page()
    await hass.config_entries.async_unload(init_integration.entry_id)
    assert not await has_page()
    await hass.config_entries.async_setup(init_integration.entry_id)
    assert await has_page()


@pytest.mark.parametrize("name", ["panel.js", "recipe-form.js", "vendor/lit-core.min.js", "strings/de.json"])
async def test_files_are_served(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_client: ClientSessionGenerator,
    name: str,
) -> None:
    """The address in the panel leads to the page's files."""
    websocket = await hass_ws_client()
    await websocket.send_json_auto_id({"type": "get_panels"})
    panel = (await websocket.receive_json())["result"][PAGE]
    module_url: str = panel["config"]["_panel_custom"]["module_url"]

    client = await hass_client()
    response = await client.get(module_url.replace("panel.js", name))

    assert response.status == HTTPStatus.OK
