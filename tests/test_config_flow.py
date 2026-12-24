"""Tests for adding the integration."""

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.recipe_collection.const import DOMAIN
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType


async def test_user_flow_needs_only_a_confirmation(hass: HomeAssistant) -> None:
    """One confirmation without any field adds a working entry."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert not result["errors"]

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Recipe Collection"
    assert result["data"] == {}
    assert result["result"].state is ConfigEntryState.LOADED


@pytest.mark.usefixtures("init_integration")
async def test_a_second_entry_is_refused(hass: HomeAssistant) -> None:
    """There is one recipe collection per Home Assistant."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_unload(hass: HomeAssistant, init_integration: MockConfigEntry) -> None:
    """The entry loads and unloads cleanly."""
    assert init_integration.state is ConfigEntryState.LOADED

    assert await hass.config_entries.async_unload(init_integration.entry_id)

    assert init_integration.state is ConfigEntryState.NOT_LOADED
