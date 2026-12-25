"""Read a recipe from the HTML of its page."""

from collections.abc import Callable
from dataclasses import asdict, dataclass
from fractions import Fraction
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit

from recipe_scrapers import scrape_html

from .ingredient_text import parse_ingredient

CHEFKOCH = "chefkoch.de"
# What Chefkoch appends to every description for search engines.
CHEFKOCH_ADVERT = re.compile(r"\s*(?:Über [\d.]+ Bewertung|Gib jetzt |Mit ► ).*", re.DOTALL)
CHEFKOCH_PLACEHOLDER = "/placeholders/"
CHEFKOCH_PORTIONS = "portionen"


class NoRecipeError(Exception):
    """The page holds no recipe that can be read."""


@dataclass(frozen=True, kw_only=True, slots=True)
class RecipeDraft:
    """A recipe that nobody has checked yet, in the JSON form of its fields, and where its picture is."""

    fields: dict[str, Any]
    image_url: str | None


def split_portions(url: str) -> tuple[str, int | None]:
    """
    Take the number of portions off a link to Chefkoch.

    With it, the recipe data of the page names those portions but keeps the amounts for the original number.

    Returns:
        The address of the original recipe, and the portions if the link has them.

    """
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    portions = dict(query).get(CHEFKOCH_PORTIONS)
    if portions is None or not _is_chefkoch(url):
        return url, None
    others = urlencode([(name, value) for name, value in query if name != CHEFKOCH_PORTIONS])
    return parts._replace(query=others).geturl(), _positive(portions)


def read_recipe(html: str, url: str, portions: int | None = None) -> RecipeDraft:
    """
    Read a recipe from its page.

    Args:
        html: The page.
        url: Its address.
        portions: Convert the amounts to this number of portions, unless one of them is not a clear number.

    Returns:
        The draft; everything but the title may be empty.

    Raises:
        NoRecipeError: If the page has no title with ingredients or steps.

    """
    try:
        scraper = scrape_html(html, org_url=url, supported_only=False)
    except Exception as err:
        raise NoRecipeError from err

    title = _text(_read(scraper.title))
    lines = _lines(_read(scraper.ingredients))
    ingredients = [parse_ingredient(line) for line in lines]
    steps = _lines(_read(scraper.instructions_list))
    if not title or not (ingredients or steps):
        raise NoRecipeError

    description = _text(_read(scraper.description))
    image = _read(scraper.image)
    if _is_chefkoch(url):
        title = title.removesuffix(f" von {_text(_read(scraper.author))}")
        description = CHEFKOCH_ADVERT.sub("", description).removeprefix(title).lstrip(" -.!")
        if CHEFKOCH_PLACEHOLDER in str(image):
            image = None

    yields = _positive(_read(scraper.yields))
    source = url
    if portions and yields and portions != yields and all(ingredient.name for ingredient in ingredients):
        ingredients = [parse_ingredient(line, Fraction(portions, yields)) for line in lines]
        yields = portions
        source = f"{url}{'&' if '?' in url else '?'}{CHEFKOCH_PORTIONS}={portions}"

    return RecipeDraft(
        fields={
            "titel": title,
            "beschreibung": description,
            "portionen": yields,
            "zeit_minuten": _positive(_read(scraper.total_time)),
            "zutaten": [asdict(ingredient) for ingredient in ingredients],
            "schritte": steps,
            "quelle_url": source,
        },
        image_url=urljoin(url, image) if isinstance(image, str) and image else None,
    )


def _read(getter: Callable[[], Any]) -> Any:
    """Return a field, or None when the page lacks it; the library has an exception for each way to lack it."""
    try:
        return getter()
    except Exception:  # noqa: BLE001 - one odd field must not lose the rest of the recipe
        return None


def _is_chefkoch(url: str) -> bool:
    host = urlsplit(url).hostname or ""
    return host == CHEFKOCH or host.endswith(f".{CHEFKOCH}")


def _text(value: object) -> str:
    return " ".join(value.replace("\u00ad", "").split()) if isinstance(value, str) else ""


def _lines(values: object) -> list[str]:
    """Return the texts of a list, without the empty ones."""
    return [line for value in values if (line := _text(value))] if isinstance(values, list) else []


def _positive(value: object) -> int | None:
    """Return the first whole number of a value such as "4 servings", if it is one a recipe can have."""
    match = re.search(r"\d+", str(value))
    return int(match[0]) or None if match and value is not None else None
