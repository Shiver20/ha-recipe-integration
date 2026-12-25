"""Tests for reading recipes from pages, with pages from disk only."""

from pathlib import Path

import pytest

from custom_components.recipe_collection.logic import NoRecipeError, read_recipe, split_portions
from custom_components.recipe_collection.web_api.recipes import CREATE_SCHEMA

CHEFKOCH = (Path(__file__).parent.parent / "fixtures" / "chefkoch.html").read_text(encoding="utf-8")
URL = "https://www.chefkoch.de/rezepte/1/Testpfannkuchen.html"


def _page(recipe: str) -> str:
    data = f'{{"@context": "https://schema.org", "@type": "Recipe", {recipe}}}'
    return f'<html><script type="application/ld+json">{data}</script></html>'


def test_a_chefkoch_page() -> None:
    """Author, advertising and invisible hyphens are gone, and the result can be stored as it is."""
    draft = read_recipe(CHEFKOCH, URL)

    assert draft.image_url == "https://img.example.com/crop-960x540/pfannkuchen.jpg"
    ingredients = draft.fields.pop("zutaten")
    assert draft.fields == {
        "titel": "Testpfannkuchen & Kompott",
        "beschreibung": "schnell gemacht.",
        "portionen": 4,
        "zeit_minuten": 35,
        "schritte": ["Alles verrühren. Kurz quellen lassen.", "In der Pfanne backen."],
        "quelle_url": URL,
    }
    assert [(item["menge"], item["einheit"], item["name"]) for item in ingredients] == [
        (250, "g", "Mehl"),
        (0.5, "Liter", "Milch"),
        (3, None, "Eier"),
        (2, "Dosen", "Apfelkompott"),
        (1, "Prise", "Salz"),
        (None, "n. B.", "Zimt"),
        (None, None, None),
    ]
    CREATE_SCHEMA({**draft.fields, "zutaten": ingredients})


def test_the_placeholder_of_chefkoch_is_no_picture() -> None:
    """A recipe without a photo comes without one."""
    page = CHEFKOCH.replace("https://img.example.com/crop-960x540/pfannkuchen.jpg", "https://x.de/placeholders/t.png")
    assert read_recipe(page, URL).image_url is None


def test_another_site_with_almost_nothing() -> None:
    """Any page with recipe data works, what it lacks stays empty, and its texts are left alone."""
    page = _page('"name": "Brot von Oma", "recipeIngredient": ["Mehl"], "image": "/brot.jpg", "recipeYield": "0"')
    draft = read_recipe(page, "https://example.com/brot")

    assert draft.image_url == "https://example.com/brot.jpg"
    assert draft.fields["titel"] == "Brot von Oma"
    assert (draft.fields["portionen"], draft.fields["zeit_minuten"], draft.fields["schritte"]) == (None, None, [])


@pytest.mark.parametrize(
    "page",
    ["", "<html><body>Kein Rezept</body></html>", _page('"name": "Nur ein Titel"'), _page('"name": 5, "x": [}')],
)
def test_pages_without_a_recipe(page: str) -> None:
    """There has to be a title, and something to cook."""
    with pytest.raises(NoRecipeError):
        read_recipe(page, URL)


@pytest.mark.parametrize(
    ("link", "address", "portions"),
    [
        (f"{URL}?portionen=8", URL, 8),
        (f"{URL}?a=1&portionen=8", f"{URL}?a=1", 8),
        (f"{URL}?portionen=x", URL, None),
        (URL, URL, None),
        ("https://example.com/?portionen=8", "https://example.com/?portionen=8", None),
    ],
)
def test_portions_in_a_link(link: str, address: str, portions: int | None) -> None:
    """Only Chefkoch gets another address, because only its data is wrong with portions in the link."""
    assert split_portions(link) == (address, portions)


def test_amounts_follow_the_portions_of_the_link() -> None:
    """Portions and amounts always belong together, also when an amount cannot be converted."""
    clear = CHEFKOCH.replace('"2 - 3 Zitrone(n)"', '"1 Zitrone(n)"')
    fields = read_recipe(clear, URL, 6).fields
    assert (fields["portionen"], fields["quelle_url"]) == (6, f"{URL}?portionen=6")
    assert [item["menge"] for item in fields["zutaten"]] == [375, 0.75, 4.5, 3, 1.5, None, 1.5]

    fields = read_recipe(CHEFKOCH, URL, 6).fields
    assert (fields["portionen"], fields["quelle_url"]) == (4, URL)
    assert fields["zutaten"][0]["menge"] == 250
