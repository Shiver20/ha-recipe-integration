"""Tests for splitting ingredients as websites write them."""

from fractions import Fraction

import pytest

from custom_components.recipe_collection.logic.ingredient_text import parse_ingredient


@pytest.mark.parametrize(
    ("text", "amount", "unit", "name"),
    [
        ("400 g Spaghetti", 400, "g", "Spaghetti"),
        ("400g Spaghetti", 400, "g", "Spaghetti"),
        ("0.5 Tasse/n Milch", 0.5, "Tasse", "Milch"),
        ("2,5 el Öl", 2.5, "EL", "Öl"),
        ("1/2 Bund Dill", 0.5, "Bund", "Dill"),
        ("2 TL, gestr. Backpulver", 2, "TL, gestr.", "Backpulver"),
        ("1 EL, gehäuft Mehl", 1, "EL, gehäuft", "Mehl"),
        ("1 Port. Udon-Nudeln", 1, "Port.", "Udon-Nudeln"),
        ("wenig Wakame", None, "wenig", "Wakame"),
        ("1 1/2 TL Salz", 1.5, "TL", "Salz"),
        ("1½ TL Salz", 1.5, "TL", "Salz"),
        ("2 Dose/n Kokosmilch", 2, "Dosen", "Kokosmilch"),
        ("1 Dose/n Kokosmilch", 1, "Dose", "Kokosmilch"),
        ("3 Blätter Salbei", 3, "Blätter", "Salbei"),
        ("7 Ei(er)", 7, None, "Eier"),
        ("1 Ei(er) (verquirlt)", 1, None, "Ei (verquirlt)"),
        ("80 g Artischocke(n) (in Öl)", 80, "g", "Artischocken (in Öl)"),
        ("2 kleine Zwiebel(n)", 2, None, "kleine Zwiebeln"),
        ("1 Gans (6 kg)", 1, None, "Gans (6 kg)"),
        ("50 g Butter/Öl", 50, "g", "Butter/Öl"),
        ("1 Glas", 1, None, "Glas"),
        ("n. B. Sesam", None, "n. B.", "Sesam"),
        ("etwas Schnittlauch", None, "etwas", "Schnittlauch"),
        ("Salz und Pfeffer", None, None, "Salz und Pfeffer"),
        ("1.000 g Mehl", 1000, "g", "Mehl"),
        ("1,500 ml water", 1500, "ml", "water"),
        ("1.000 Gramm Mehl", 1000, None, "Gramm Mehl"),
        ("0,125 l Milch", 0.125, "l", "Milch"),
        ("1⅞ cups milk", 1.875, "cups", "milk"),
        ("2 x 400 g Tomaten", 2, None, "x 400 g Tomaten"),
    ],
)
def test_clean_split(text: str, amount: float | None, unit: str | None, name: str) -> None:
    """Amount, unit and name come apart, and the original text stays."""
    ingredient = parse_ingredient(text)
    assert (ingredient.menge, ingredient.einheit, ingredient.name) == (amount, unit, name)
    assert ingredient.originaltext == text


@pytest.mark.parametrize(
    "text",
    [
        "2-3 Zwiebeln",
        "2 - 3 Zwiebel(n)",
        "2 bis 3 Eier",
        "2 oder 3 Eier",
        "2 to 3 onions",
        "2 or 3 onions",
        "1 1/2 - 2 TL Salz",
        "½ bis 1 TL Salz",
        "1.500 kg Hackfleisch",
        "1.234,5 g Mehl",
        "1/0 Liter Wasser",
        "1.2.3 Mehl",
        "500",
    ],
)
def test_no_guessing(text: str) -> None:
    """An amount that is not one clear number leaves only the original text."""
    ingredient = parse_ingredient(text)
    assert (ingredient.menge, ingredient.einheit, ingredient.name) == (None, None, None)
    assert ingredient.originaltext == text


@pytest.mark.parametrize(
    ("text", "factor", "amount", "unit", "name", "original"),
    [
        ("1 Dose/n Kokosmilch", Fraction(4, 2), 2, "Dosen", "Kokosmilch", "2 Dose/n Kokosmilch"),
        ("2 Zwiebel(n)", Fraction(2, 4), 1, None, "Zwiebel", "1 Zwiebel(n)"),
        ("100 g Mehl", Fraction(1, 3), 33.33, "g", "Mehl", "33.33 g Mehl"),
        ("1.000 g Mehl", Fraction(2), 2000, "g", "Mehl", "2000 g Mehl"),
        ("etwas Salz", Fraction(2), None, "etwas", "Salz", "etwas Salz"),
    ],
)
def test_other_portions(
    text: str, factor: Fraction, amount: float | None, unit: str | None, name: str, original: str
) -> None:
    """The amount, the form of the words and the original text all follow the factor."""
    ingredient = parse_ingredient(text, factor)
    assert (ingredient.menge, ingredient.einheit, ingredient.name) == (amount, unit, name)
    assert ingredient.originaltext == original
