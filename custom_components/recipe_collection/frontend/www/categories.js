import { normalize } from "./recipes.js";

const PRESETS = [
  "starter",
  "soup",
  "salad",
  "main_course",
  "side_dish",
  "dessert",
  "cake",
  "bread",
  "breakfast",
  "snack",
  "sauce",
  "drink",
];

/** Return the categories the page always offers, in the user's language. */
export const presetCategories = (t) => PRESETS.map((name) => t(`category_${name}`));

/** Return the presets and then the user's own, sorted; names that differ only in case or accents count as one. */
export const allCategories = (presets, own, language) => {
  const known = new Map();
  for (const name of [...presets, ...[...own].sort((a, b) => a.localeCompare(b, language))]) {
    if (!known.has(normalize(name))) known.set(normalize(name), name);
  }
  return [...known.values()];
};

/** Return the categories that have a recipe, in the same order. */
export const usedCategories = (presets, recipes, language) => {
  const tags = recipes.flatMap((recipe) => recipe.tags);
  const used = new Set(tags.map(normalize));
  return allCategories(presets, tags, language).filter((name) => used.has(normalize(name)));
};

export const hasCategory = (chosen, name) => chosen.some((other) => normalize(other) === normalize(name));

export const toggleCategory = (chosen, name) =>
  hasCategory(chosen, name)
    ? chosen.filter((other) => normalize(other) !== normalize(name))
    : [...chosen, name];

/** Choose what the user typed, in the spelling of a known category if there is one. */
export const addCategory = (chosen, text, known) => {
  const typed = text.trim().replace(/\s+/g, " ");
  if (!typed || hasCategory(chosen, typed)) return chosen;
  return [...chosen, known.find((name) => normalize(name) === normalize(typed)) ?? typed];
};
