const load = async (language) => {
  const response = await fetch(new URL(`./strings/${language}.json`, import.meta.url));
  return response.ok ? response.json() : {};
};

/** Return a function that looks up a text in the user's language, with English for whatever it lacks. */
export const loadStrings = async (language) => {
  const base = language.split("-")[0];
  const [english, own] = await Promise.all([load("en"), base === "en" ? {} : load(base)]);
  const strings = { ...english, ...own };
  const plural = new Intl.PluralRules(language);

  return (key, values = {}) => {
    const text = strings[key] ?? strings[`${key}_${plural.select(values.count)}`] ?? key;
    return text.replace(/\{(\w+)\}/g, (_, name) => values[name]);
  };
};
