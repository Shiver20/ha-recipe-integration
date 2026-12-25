"""Tests for the shopping list WebSocket commands, against a real to-do list of Home Assistant."""

from typing import Any
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, MockUser
from pytest_homeassistant.typing import MockHAClientWebSocket, WebSocketGenerator

from custom_components.recipe_collection.const import CONF_SHOPPING_LIST
from homeassistant.components.local_todo.const import CONF_STORAGE_KEY, CONF_TODO_LIST_NAME
from homeassistant.components.local_todo.todo import LocalTodoListEntity
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

GROCERIES = "todo.groceries"
ITEMS = ["600 g Spaghetti", "6 Eier", "Salz nach Geschmack"]


async def _call(client: MockHAClientWebSocket, command: str, **payload: Any) -> dict[str, Any]:
    """Send a shopping list command and return the whole response."""
    await client.send_json_auto_id({"type": f"recipe_collection/shopping_list/{command}", **payload})
    return await client.receive_json()


async def _items(hass: HomeAssistant) -> list[str]:
    """Return what is on the list."""
    response = await hass.services.async_call(
        "todo", "get_items", {"entity_id": GROCERIES}, blocking=True, return_response=True
    )
    assert response is not None
    todo_list: Any = response[GROCERIES]
    return [item["summary"] for item in todo_list["items"]]


@pytest.fixture
async def groceries(hass: HomeAssistant, init_integration: MockConfigEntry, tmp_path: Any) -> None:
    """Set up a to-do list and choose it in the options."""
    entry = MockConfigEntry(domain="local_todo", data={CONF_TODO_LIST_NAME: "Groceries", CONF_STORAGE_KEY: "groceries"})
    entry.add_to_hass(hass)
    with patch("homeassistant.components.local_todo.STORAGE_PATH", str(tmp_path / "{key}.ics")):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    hass.config_entries.async_update_entry(init_integration, options={CONF_SHOPPING_LIST: GROCERIES})


@pytest.mark.usefixtures("groceries")
async def test_items_arrive_in_order(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """The page learns the name of the list, and every item lands on it."""
    client = await hass_ws_client()

    assert (await _call(client, "get"))["result"] == {"name": "Groceries"}
    assert (await _call(client, "add", items=ITEMS))["result"] == {"added": 3, "error": None}
    assert await _items(hass) == ITEMS


@pytest.mark.usefixtures("groceries")
async def test_a_failure_reports_what_already_arrived(hass: HomeAssistant, hass_ws_client: WebSocketGenerator) -> None:
    """The page can tell which items are on the list when a later one fails."""
    client = await hass_ws_client()
    create = LocalTodoListEntity.async_create_todo_item

    async def fail_on_eggs(self: LocalTodoListEntity, item: Any) -> None:
        if item.summary == "6 Eier":
            msg = "List is full"
            raise HomeAssistantError(msg)
        await create(self, item)

    with patch.object(LocalTodoListEntity, "async_create_todo_item", fail_on_eggs):
        response = await _call(client, "add", items=ITEMS)

    assert response["result"]["added"] == 1
    assert response["result"]["error"]["message"] == "List is full"
    assert await _items(hass) == ITEMS[:1]


@pytest.mark.usefixtures("groceries")
async def test_permissions_of_the_user_apply(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    """A user who may not control the list cannot fill it through the page either."""
    client = await hass_ws_client(hass, hass_read_only_access_token)

    response = await _call(client, "add", items=ITEMS)

    assert response["error"]["code"] == "unauthorized"
    assert await _items(hass) == []


@pytest.mark.usefixtures("groceries")
async def test_ordinary_users_may_add(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    hass_access_token: str,
    hass_admin_user: MockUser,
) -> None:
    """Adding needs no administrator rights."""
    user_group = await hass.auth.async_get_group("system-users")
    assert user_group is not None
    hass_admin_user.groups = [user_group]
    client = await hass_ws_client(hass, hass_access_token)

    assert (await _call(client, "add", items=ITEMS[:1]))["result"] == {"added": 1, "error": None}


async def test_no_list_chosen(init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator) -> None:
    """Without a choice there is no name, and adding explains itself."""
    client = await hass_ws_client()

    assert (await _call(client, "get"))["result"] == {"name": None}
    response = await _call(client, "add", items=ITEMS)
    assert response["error"]["translation_key"] == "shopping_list_unavailable"


async def test_deleted_or_unavailable_list(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """Home Assistant would drop items for such a list in silence, so the command refuses them."""
    hass.config_entries.async_update_entry(init_integration, options={CONF_SHOPPING_LIST: GROCERIES})
    client = await hass_ws_client()

    assert (await _call(client, "get"))["result"] == {"name": None}
    assert not (await _call(client, "add", items=ITEMS))["success"]

    hass.states.async_set(GROCERIES, STATE_UNAVAILABLE)
    assert not (await _call(client, "add", items=ITEMS))["success"]


@pytest.mark.parametrize("items", [[], [" "], "Eier"])
async def test_invalid_items(init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator, items: Any) -> None:
    """Nothing to add is an error, not a silent success."""
    client = await hass_ws_client()
    assert (await _call(client, "add", items=items))["error"]["code"] == "invalid_format"


async def test_commands_need_a_loaded_entry(
    hass: HomeAssistant, init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    """After unloading, both commands say so."""
    await hass.config_entries.async_unload(init_integration.entry_id)
    client = await hass_ws_client()

    for command, payload in (("get", {}), ("add", {"items": ITEMS})):
        assert (await _call(client, command, **payload))["error"]["code"] == "not_found"
