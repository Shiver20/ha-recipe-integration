const FRACTIONS = { "½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅛": "1/8" };

/** Read an amount as people write it: null when empty, NaN when it is no number. */
export const parseAmount = (text) => {
  const amount = text.replace(/[½⅓⅔¼¾⅛]/g, (sign) => ` ${FRACTIONS[sign]}`).trim();
  if (!amount) return null;
  const fraction = /^(?:(\d+)\s+)?(\d+)\s*\/\s*([1-9]\d*)$/.exec(amount);
  if (fraction) return Number(fraction[1] ?? 0) + Number(fraction[2]) / Number(fraction[3]);
  return /^\d+(?:[.,]\d+)?$/.test(amount) ? Number(amount.replace(",", ".")) : NaN;
};

const formatNumber = (number, language) =>
  new Intl.NumberFormat(language, { maximumFractionDigits: 2, useGrouping: false }).format(number);

/** Return amount and unit for display, such as "400 g", or an empty text. */
export const amountText = ({ menge, einheit }, language) =>
  [menge == null ? "" : formatNumber(menge, language), einheit].filter(Boolean).join(" ");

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
    menge: parseAmount(amount),
    einheit: unit || null,
    name,
    originaltext: [amount, unit, name].filter(Boolean).join(" "),
  };
};
