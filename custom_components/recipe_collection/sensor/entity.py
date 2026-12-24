"""Sensor entity for recipe_collection."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from custom_components.recipe_collection.entity import RecipeCollectionEntity
from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.helpers.typing import StateType


@dataclass(frozen=True, kw_only=True)
class RecipeCollectionSensorEntityDescription(SensorEntityDescription):
    """Describes a sensor and how to read it from coordinator data."""

    value_fn: Callable[[dict[str, Any]], StateType]


class RecipeCollectionSensor(SensorEntity, RecipeCollectionEntity):
    """Sensor backed by one value in the coordinator payload."""

    entity_description: RecipeCollectionSensorEntityDescription

    @property
    def native_value(self) -> StateType:
        """Return the value read from coordinator data."""
        return self.entity_description.value_fn(self.coordinator.data)
