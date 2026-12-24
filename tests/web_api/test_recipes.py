"""Tests for the recipe WebSocket commands."""

from typing import Any

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import MockHAClientWebSocket, WebSocketGenerator

from homeassistant.core import HomeAssistant

PREFIX = "recipe_collection/recipes"
CARBONARA: dict[str, Any] = {
    "titel": "Spaghetti Carbonara",
    "beschreibung": "Ohne Sahne",
    "portionen": 4,
    "zeit_minuten": 25,
    "zutaten": [
        {"originaltext": "400 g Spaghetti", "menge": 400.0, "einheit": "g", "name": "Spaghetti"},
        {"originaltext": "Salz nach Geschmack", "menge": None, "einheit": None, "name": None},
    ],
    "schritte": ["Nudeln kochen", "Speck braten"],
    "quelle_url": "https://www.example.com/carbonara",
    "tags": ["Pasta"],
}


async def _call(client: MockHAClientWebSocket, command: str, **payload: Any) -> dict[str, Any]:
    """Send a recipe command and return the whole response."""
    await client.send_json_auto_id({"type": f"{PREFIX}/{command}", **payload})
    return await client.receive_json()


@pytest.fixture
async def client(init_integration: MockConfigEntry, hass_ws_client: WebSocketGenerator) -> MockHAClientWebSocket:
    """Return a WebSocket client of an administrator, with the integration set up."""
    return await hass_ws_client()


async def test_create_from_a_form_with_only_a_title(client: MockHAClientWebSocket) -> None:
    """The page sends every field, and the ones left empty are accepted."""
    empty = {
        "beschreibung": "",
        "portionen": None,
        "zeit_minuten": None,
        "zutaten": [],
        "schritte": [],
        "quelle_url": None,
    }
    response = await _call(client, "create", recipe={"titel": "Pfannkuchen", **empty})
    assert response["success"]
    assert response["result"].items() >= empty.items()


async def test_create_get_and_list(client: MockHAClientWebSocket) -> None:
    """A created recipe comes back complete from every reading command."""
    created = (await _call(client, "create", recipe=CARBONARA))["result"]

    assert created == CARBONARA | {
        "id": created["id"],
        "bild": None,
        "erstellt_am": created["erstellt_am"],
        "geaendert_am": created["erstellt_am"],
    }
    assert (await _call(client, "get", recipe_id=created["id"]))["result"] == created
    assert (await _call(client, "list"))["result"] == [created]


async def test_list_is_empty_at_first(client: MockHAClientWebSocket) -> None:
    """A new collection has no recipes."""
    assert (await _call(client, "list"))["result"] == []


async def test_a_title_is_enough(client: MockHAClientWebSocket) -> None:
    """Everything but the title may be left out."""
    created = (await _call(client, "create", recipe={"titel": "  Notiz  "}))["result"]

    assert created["titel"] == "Notiz"
    assert created["zutaten"] == []
    assert created["portionen"] is None


async def test_update_changes_only_the_given_fields(
    client: MockHAClientWebSocket,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Other fields, the ID and the creation time stay; the change time moves on."""
    created = (await _call(client, "create", recipe=CARBONARA))["result"]
    freezer.tick(60)

    updated = (await _call(client, "update", recipe_id=created["id"], recipe={"portionen": 6}))["result"]

    assert updated["geaendert_am"] > created["geaendert_am"]
    assert updated == created | {"portionen": 6, "geaendert_am": updated["geaendert_am"]}
    assert (await _call(client, "get", recipe_id=created["id"]))["result"] == updated


async def test_delete_removes_only_that_recipe(client: MockHAClientWebSocket) -> None:
    """The deleted recipe is gone and the other one stays."""
    deleted = (await _call(client, "create", recipe=CARBONARA))["result"]
    kept = (await _call(client, "create", recipe={"titel": "Käsekuchen"}))["result"]

    assert (await _call(client, "delete", recipe_id=deleted["id"]))["success"]

    assert (await _call(client, "list"))["result"] == [kept]


@pytest.mark.parametrize(
    ("command", "payload"),
    [
        pytest.param("get", {}, id="get"),
        pytest.param("update", {"recipe": {"titel": "Neu"}}, id="update"),
        pytest.param("delete", {}, id="delete"),
    ],
)
async def test_an_unknown_recipe_is_reported(
    client: MockHAClientWebSocket,
    command: str,
    payload: dict[str, Any],
) -> None:
    """The page gets an error it can translate."""
    response = await _call(client, command, recipe_id="missing", **payload)

    assert not response["success"]
    assert response["error"] == {
        "code": "not_found",
        "message": "Recipe missing was not found",
        "translation_domain": "recipe_collection",
        "translation_key": "recipe_not_found",
        "translation_placeholders": {"recipe_id": "missing"},
    }


@pytest.mark.parametrize(
    "recipe",
    [
        pytest.param({}, id="no-title"),
        pytest.param({"titel": "   "}, id="blank-title"),
        pytest.param({"titel": "A", "zutaten": [{"name": "Eier"}]}, id="ingredient-without-original-text"),
        pytest.param({"titel": "A", "zutaten": [{"originaltext": "x", "menge": -1}]}, id="negative-amount"),
        pytest.param({"titel": "A", "portionen": 0}, id="no-portions"),
        pytest.param({"titel": "A", "quelle_url": "javascript:alert(1)"}, id="script-as-source"),
        pytest.param({"titel": "A", "id": "own"}, id="own-id"),
        pytest.param({"titel": "A", "bild": "../secrets.yaml"}, id="own-image-path"),
    ],
)
async def test_an_invalid_recipe_is_refused(client: MockHAClientWebSocket, recipe: dict[str, Any]) -> None:
    """Nothing invalid is stored, neither as a new recipe nor as a change."""
    response = await _call(client, "create", recipe=recipe)

    assert response["error"]["code"] == "invalid_format"
    assert (await _call(client, "list"))["result"] == []


async def test_an_update_cannot_replace_the_id(client: MockHAClientWebSocket) -> None:
    """Fields the integration owns are refused in a change too."""
    created = (await _call(client, "create", recipe=CARBONARA))["result"]

    response = await _call(client, "update", recipe_id=created["id"], recipe={"id": "own"})

    assert response["error"]["code"] == "invalid_format"
    assert (await _call(client, "list"))["result"] == [created]


@pytest.mark.usefixtures("init_integration")
async def test_a_user_who_is_no_admin_may_edit(
    hass: HomeAssistant,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_access_token: str,
) -> None:
    """Every signed-in user can create, change and delete recipes."""
    client = await hass_ws_client(hass, hass_read_only_access_token)

    created = (await _call(client, "create", recipe=CARBONARA))["result"]
    assert (await _call(client, "update", recipe_id=created["id"], recipe={"titel": "Neu"}))["success"]
    assert (await _call(client, "delete", recipe_id=created["id"]))["success"]


async def test_commands_need_a_loaded_entry(
    hass: HomeAssistant,
    client: MockHAClientWebSocket,
    init_integration: MockConfigEntry,
) -> None:
    """An unloaded integration answers with an error instead of stale recipes."""
    await hass.config_entries.async_unload(init_integration.entry_id)

    response = await _call(client, "list")

    assert response["error"]["code"] == "not_found"
    assert response["error"]["translation_key"] == "not_set_up"
