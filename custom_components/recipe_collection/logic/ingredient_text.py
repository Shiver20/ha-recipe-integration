"""Split an ingredient as a website writes it, such as "2 Dose/n Kokosmilch", into amount, unit and name."""

from fractions import Fraction
import re

from .recipe import Ingredient

FRACTION_SIGNS = {
    "½": "1/2",
    "⅓": "1/3",
    "⅔": "2/3",
    "¼": "1/4",
    "¾": "3/4",
    "⅛": "1/8",
    "⅜": "3/8",
    "⅝": "5/8",
    "⅞": "7/8",
}

# Singular and plural; a unit that is not listed stays part of the name, where it does no harm.
UNITS = (
    *((unit, unit) for unit in ("g", "kg", "mg", "ml", "cl", "dl", "l", "cm", "EL", "TL", "Msp.")),
    *((unit, unit) for unit in ("Pck.", "Pkt.", "Port.")),
    *((unit, unit) for unit in ("Becher", "Beutel", "Bund", "Glas", "Liter", "Paar", "Schuss", "Spritzer", "Stück")),
    *((unit, unit) for unit in ("Tropfen", "Würfel", "Zentimeter", "oz", "lb", "tbsp", "tsp")),
    *((unit, f"{unit}n") for unit in ("Dose", "Ecke", "Flasche", "Kugel", "Prise", "Rolle", "Scheibe", "Stange")),
    *((unit, f"{unit}n") for unit in ("Tafel", "Tasse", "Tüte", "Zehe")),
    *((unit, f"{unit}e") for unit in ("Paket", "Zweig")),
    *((unit, f"{unit}en") for unit in ("Packung", "Portion")),
    ("Blatt", "Blätter"),
    ("Handvoll", "Handvoll"),
    ("Kopf", "Köpfe"),
    ("Stiel", "Stiele"),
    ("cup", "cups"),
)
SINGULAR = {form.lower(): singular for singular, plural in UNITS for form in (singular, plural)}
PLURAL = dict(UNITS)
WITHOUT_AMOUNT = ("n. B.", "etwas", "evtl.", "einige", "wenig")

NUMBER = r"\d+\s+\d+/\d+|\d+/\d+|\d+(?:[.,]\d+)?"
# No second number may follow, as in "2-3", "2 bis 3" or "1 1/2 - 2".
AMOUNT = re.compile(rf"({NUMBER})(?!\d|[.,]\d|\s+\d+/\d|\s*(?:[-\u2013/]|bis|to|oder|or)\s*\d)\s*(.+)", re.DOTALL)
# "1.000 g" is a thousand, but "1.500 kg" is one and a half in English and more than a kitchen holds in German.
THREE_DIGITS = re.compile(r"[1-9]\d{0,2}[.,]\d{3}")
SMALL_UNIT = re.compile(r"(?:m?g|ml|gramm?|grams?|milliliters?)\b", re.IGNORECASE)
SPOONFUL = re.compile(r"([ET]L), (gestr\.|gehäuft|geh\.) (.+)", re.IGNORECASE | re.DOTALL)
ENDING = "nen|en|er|es|se|e|n|s"
OPTIONAL_ENDING = re.compile(rf"(?<=[^\W\d_])(?:\(({ENDING})\)|/({ENDING})\b)")


def parse_ingredient(text: str, factor: Fraction = Fraction(1)) -> Ingredient:
    """
    Split an ingredient, and multiply its amount and the one in its original text by the factor.

    Returns:
        The ingredient with its original text; amount, unit and name are empty if the text does not split cleanly.

    """
    text = " ".join(text.replace("\u00ad", "").split())
    normal = re.sub(f"[{''.join(FRACTION_SIGNS)}]", lambda sign: f" {FRACTION_SIGNS[sign[0]]}", text).strip()

    if match := AMOUNT.fullmatch(normal):
        amount = _number(match[1], match[2])
        if amount is None:
            return Ingredient(originaltext=text)
        if factor != 1:
            amount = round(amount * float(factor), 2)
            text = f"{amount:g} {match[2]}"
        unit, name = _split_unit(match[2], many=amount > 1)
        return Ingredient(
            originaltext=text,
            menge=amount,
            einheit=unit,
            name=_resolve_endings(name, many=unit is not None or amount > 1),
        )

    if not text or text[0].isnumeric():
        return Ingredient(originaltext=text)
    for prefix in WITHOUT_AMOUNT:
        if text.lower().startswith(f"{prefix.lower()} "):
            return Ingredient(
                originaltext=text, einheit=prefix, name=_resolve_endings(text[len(prefix) + 1 :], many=True)
            )
    return Ingredient(originaltext=text, name=_resolve_endings(text, many=True))


def _number(text: str, rest: str) -> float | None:
    """Return the number in front of the rest, or None for a division by zero or an unclear separator."""
    if THREE_DIGITS.fullmatch(text):
        return float(re.sub("[.,]", "", text)) if SMALL_UNIT.match(rest) else None
    try:
        return float(sum(Fraction(part) for part in text.replace(",", ".").split()))
    except ZeroDivisionError:
        return None


def _split_unit(text: str, *, many: bool) -> tuple[str | None, str]:
    """Take a known unit off the front, unless nothing would be left for the name."""
    if match := SPOONFUL.fullmatch(text):
        return f"{match[1].upper()}, {match[2].lower()}", match[3]
    first, _, rest = text.partition(" ")
    singular = SINGULAR.get(OPTIONAL_ENDING.sub("", first).lower())
    if singular is None or not rest:
        return None, text
    return (PLURAL[singular] if many else singular), rest


def _resolve_endings(name: str, *, many: bool) -> str:
    """Turn "Zwiebel(n)" and "Dose/n" into the form that fits the amount."""
    return OPTIONAL_ENDING.sub(lambda ending: (ending[1] or ending[2]) if many else "", name)
