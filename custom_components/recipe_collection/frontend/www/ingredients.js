const FRACTIONS = {
  "½": "1/2",
  "⅓": "1/3",
  "⅔": "2/3",
  "¼": "1/4",
  "¾": "3/4",
  "⅛": "1/8",
  "⅜": "3/8",
  "⅝": "5/8",
  "⅞": "7/8",
};
const FRACTION_SIGNS = Object.keys(FRACTIONS).join("");
const SMALL_UNIT = /^(?:m?g|ml|gramm?|grams?|milliliters?)$/i;

/**
 * Read an amount as people write it: null when empty, NaN when it is no clear number.
 *
 * "1.000 g" is a thousand. With other units the separator could mean either, so the user has to say.
 */
export const parseAmount = (text, unit = "") => {
  const amount = text.replace(new RegExp(`[${FRACTION_SIGNS}]`, "g"), (sign) => ` ${FRACTIONS[sign]}`).trim();
  if (!amount) return null;
  if (/^[1-9]\d{0,2}[.,]\d{3}$/.test(amount)) {
    return SMALL_UNIT.test(unit.trim()) ? Number(amount.replace(/[.,]/, "")) : NaN;
  }
  const fraction = /^(?:(\d+)\s+)?(\d+)\s*\/\s*([1-9]\d*)$/.exec(amount);
  if (fraction) return Number(fraction[1] ?? 0) + Number(fraction[2]) / Number(fraction[3]);
  return /^\d+(?:[.,]\d+)?$/.test(amount) ? Number(amount.replace(",", ".")) : NaN;
};

const formatNumber = (number, language) =>
  new Intl.NumberFormat(language, { maximumFractionDigits: 2, useGrouping: false }).format(number);

/** Return amount and unit for display, such as "400 g", or an empty text. */
export const amountText = ({ menge, einheit }, language) =>
  [menge == null ? "" : formatNumber(menge, language), einheit].filter(Boolean).join(" ");

/** Return the ingredient for `factor` times the portions, rounded to what a kitchen can weigh. */
export const scale = (ingredient, factor) => {
  if (ingredient.menge == null || factor === 1) return ingredient;
  const amount = ingredient.menge * factor;
  const digits = amount >= 100 ? 0 : amount >= 10 ? 1 : 2;
  return { ...ingredient, menge: Number(amount.toFixed(digits)) };
};

/** Tell whether an ingredient names an amount that was never split off, so that `scale` cannot change it. */
export const hasFixedAmount = ({ menge, originaltext }) =>
  menge == null && new RegExp(`[\\d${FRACTION_SIGNS}]`).test(originaltext);

/** Return an ingredient as one line for the shopping list. */
export const shoppingItem = (ingredient, language) =>
  ingredient.name && ingredient.menge != null
    ? `${amountText(ingredient, language)} ${ingredient.name}`
    : ingredient.originaltext;

export const emptyRow = () => ({ amount: "", unit: "", name: "", original: null });

/** Turn a stored ingredient into form fields; one that was never split shows its original text. */
export const toRow = (ingredient, language) =>
  ingredient.name
    ? {
        amount: ingredient.menge == null ? "" : formatNumber(ingredient.menge, language),
        unit: ingredient.einheit ?? "",
        name: ingredient.name,
        original: ingredient,
      }
    : { ...emptyRow(), name: ingredient.originaltext, original: ingredient };

export const isEmptyRow = (row) => ![row.amount, row.unit, row.name].some((text) => text.trim());

/** Turn form fields into an ingredient; an untouched row keeps its original text and its exact amount. */
export const fromRow = (row, language) => {
  if (row.original) {
    const before = toRow(row.original, language);
    if (["amount", "unit", "name"].every((field) => row[field] === before[field])) return row.original;
  }
  const [amount, unit, name] = [row.amount, row.unit, row.name].map((text) => text.trim());
  return {
    menge: parseAmount(amount, unit),
    einheit: unit || null,
    name,
    originaltext: [amount, unit, name].filter(Boolean).join(" "),
  };
};
