"""Recipes and their ingredients; the field names are the ones in docs/PLAN.md."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from typing import Any, Self


@dataclass(frozen=True, kw_only=True, slots=True)
class Ingredient:
    """One ingredient line; only the original text is certain to exist."""

    originaltext: str
    menge: float | None = None
    einheit: str | None = None
    name: str | None = None


@dataclass(frozen=True, kw_only=True, slots=True)
class Recipe:
    """One recipe, with its timestamps as ISO 8601 in UTC."""

    id: str
    titel: str
    erstellt_am: str
    geaendert_am: str
    beschreibung: str = ""
    portionen: int | None = None
    zeit_minuten: int | None = None
    zutaten: list[Ingredient] = field(default_factory=list)
    schritte: list[str] = field(default_factory=list)
    bild: str | None = None
    quelle_url: str | None = None
    tags: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """
        Build a recipe from its JSON form.

        Returns:
            The recipe, with its ingredients parsed.

        """
        ingredients = [Ingredient(**ingredient) for ingredient in data.get("zutaten", [])]
        return cls(**{**data, "zutaten": ingredients})

    def as_dict(self) -> dict[str, Any]:
        """
        Return the JSON form that from_dict() reads.

        Returns:
            Every field, with the ingredients as dictionaries.

        """
        return asdict(self)
