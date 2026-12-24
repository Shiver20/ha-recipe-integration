"""Tests for the recipe data model."""

import json

import pytest

from custom_components.recipe_collection.logic import Ingredient, Recipe


@pytest.mark.unit
def test_a_recipe_survives_json() -> None:
    """The JSON form holds everything needed to build the same recipe again."""
    recipe = Recipe(
        id="1",
        titel="Spaghetti Carbonara",
        erstellt_am="2026-12-24T12:00:00+00:00",
        geaendert_am="2026-12-24T12:00:00+00:00",
        portionen=4,
        zutaten=[
            Ingredient(originaltext="400 g Spaghetti", menge=400, einheit="g", name="Spaghetti"),
            Ingredient(originaltext="Salz und Pfeffer nach Geschmack"),
        ],
        schritte=["Nudeln kochen"],
        tags=["Pasta"],
    )

    assert Recipe.from_dict(json.loads(json.dumps(recipe.as_dict()))) == recipe
