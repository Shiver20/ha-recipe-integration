/** Reduce a text to what counts when two are compared: neither case nor accents. */
export const normalize = (text) =>
  text
    .toLowerCase()
    .replaceAll("ß", "ss")
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "");

/** Return the recipes whose title, tags and ingredients contain every word of the query, sorted by title. */
export const findRecipes = (recipes, query, language) => {
  const words = normalize(query).split(/\s+/).filter(Boolean);
  return recipes
    .filter((recipe) => {
      const ingredients = recipe.zutaten.flatMap(({ originaltext, name }) => [originaltext, name ?? ""]);
      const text = normalize([recipe.titel, ...recipe.tags, ...ingredients].join("\n"));
      return words.every((word) => text.includes(word));
    })
    .sort((a, b) => a.titel.localeCompare(b.titel, language));
};

const DISHES = [
  { icon: "noodles", color: "#e5a00d", words: ["nudel", "spaghetti", "pasta", "penne", "lasagne", "noodle"] },
  { icon: "soup", color: "#f0845c", words: ["suppe", "eintopf", "soup", "stew", "curry"] },
  { icon: "pizza", color: "#f26d6d", words: ["pizza", "flammkuchen"] },
  { icon: "salad", color: "#4cba54", words: ["salat", "salad", "bowl"] },
  { icon: "cake", color: "#ec7fb0", words: ["kuchen", "torte", "muffin", "keks", "cake", "cookie"] },
  { icon: "fish", color: "#2bbfa4", words: ["fisch", "lachs", "forelle", "garnele", "fish", "salmon", "tuna"] },
  { icon: "bread", color: "#c99452", words: ["brot", "brotchen", "bread"] },
];
const OTHER_COLORS = ["#7f9cf5", "#b58df0", "#5fb3d9", "#d9a05f"];

/** Pick the picture for a recipe without a photo; in a compound such as "Nudelsalat" the last part counts. */
export const illustrate = ({ id, titel }) => {
  for (const word of normalize(titel).split(/[^\p{L}]+/u)) {
    const found = DISHES.map((dish) => ({ dish, end: Math.max(...dish.words.map((w) => endOf(word, w))) }))
      .filter(({ end }) => end > 0)
      .sort((a, b) => b.end - a.end);
    if (found.length) return found[0].dish;
  }
  const sum = [...id].reduce((total, letter) => total + letter.codePointAt(0), 0);
  return { icon: "silverware", color: OTHER_COLORS[sum % OTHER_COLORS.length] };
};

const endOf = (word, part) => (word.includes(part) ? word.lastIndexOf(part) + part.length : 0);

/** Return the site a link leads to, such as "chefkoch.de". */
export const siteOf = (url) => (URL.canParse(url) ? new URL(url).hostname.replace(/^www\./, "") : url);

/** Find the link in what the user pasted, which on a phone is often a whole sentence; empty when there is none. */
export const linkIn = (text) => {
  const found =
    /https?:\/\/\S+/i.exec(text)?.[0] ?? (/^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(text.trim()) ? text.trim() : "");
  const url = found && !/^https?:/i.test(found) ? `https://${found}` : found;
  return URL.canParse(url) ? url : "";
};

export const toLines = (text) =>
  text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
