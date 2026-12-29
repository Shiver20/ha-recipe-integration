import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";

const WWW = new URL("../../custom_components/recipe_collection/frontend/www/", import.meta.url);
const load = (name) => import(new URL(name, WWW));
const read = (name) => readFileSync(new URL(name, WWW), "utf8");

const { amountText, emptyRow, fromRow, hasFixedAmount, isEmptyRow, parseAmount, scale, shoppingItem, toRow } =
  await load("ingredients.js");
const { findRecipes, illustrate, linkIn, siteOf, toLines } = await load("recipes.js");
const { addCategory, allCategories, presetCategories, toggleCategory, usedCategories } = await load("categories.js");

const recipe = (titel, zutaten = [], tags = []) => ({ id: titel, titel, zutaten, tags });

test("amounts are read the way people write them", () => {
  const amounts = { 4: 4, "1,5": 1.5, 1.5: 1.5, "1/2": 0.5, "1 1/2": 1.5, "½": 0.5, "1½": 1.5, " 2 ": 2, "": null };
  for (const [text, expected] of Object.entries(amounts)) assert.equal(parseAmount(text), expected, text);
  for (const text of ["viel", "-1", "1/0", "2-3", "1,2,3"]) assert.ok(Number.isNaN(parseAmount(text)), text);
});

test("a separator in front of three digits is only read where it is clear", () => {
  assert.equal(parseAmount("1.000", "g"), 1000);
  assert.equal(parseAmount("1,500", " ML "), 1500);
  assert.equal(parseAmount("0,125", "l"), 0.125);
  assert.equal(parseAmount("1⅞"), 1.875);
  for (const unit of ["kg", ""]) assert.ok(Number.isNaN(parseAmount("1.500", unit)), unit);
  assert.equal(fromRow({ ...emptyRow(), amount: "1.000", unit: "g", name: "Mehl" }, "de").menge, 1000);
});

test("amounts are shown in the user's language", () => {
  assert.equal(amountText({ menge: 1.5, einheit: "l" }, "de"), "1,5 l");
  assert.equal(amountText({ menge: 1.5, einheit: "l" }, "en"), "1.5 l");
  assert.equal(amountText({ menge: null, einheit: "nach Geschmack" }, "de"), "nach Geschmack");
  assert.equal(amountText({ menge: 0, einheit: null }, "de"), "0");
});

test("an ingredient nobody touched is saved unchanged", () => {
  const third = { menge: 1 / 3, einheit: "l", name: "Sahne", originaltext: "ein Drittel Liter Sahne" };
  const unsplit = { menge: null, einheit: null, name: null, originaltext: "etwas Parmesan" };
  for (const ingredient of [third, unsplit]) assert.equal(fromRow(toRow(ingredient, "de"), "de"), ingredient);
});

test("a changed ingredient gets a new original text", () => {
  const row = { ...toRow({ menge: 4, einheit: null, name: "Eier", originaltext: "4 Eier" }, "de"), amount: "6" };
  assert.deepEqual(fromRow(row, "de"), { menge: 6, einheit: null, name: "Eier", originaltext: "6 Eier" });
  assert.ok(isEmptyRow(emptyRow()));
  assert.ok(!isEmptyRow(row));
});

test("amounts follow the portions and are rounded for the kitchen", () => {
  const forSix = (menge) => scale({ menge }, 6 / 4).menge;
  assert.equal(forSix(400), 600);
  assert.equal(forSix(1), 1.5);
  assert.equal(forSix(0.25), 0.38);
  assert.equal(forSix(8.25), 12.4);
  assert.equal(forSix(125), 188);
  assert.equal(forSix(null), null);
  const exact = { menge: 1 / 3 };
  assert.equal(scale(exact, 1), exact);
});

test("the shopping list gets converted amounts, or the original text where there is none", () => {
  const item = (ingredient, factor = 1.5) => shoppingItem(scale(ingredient, factor), "de");
  const flour = { menge: 0.5, einheit: "kg", name: "Mehl", originaltext: "1/2 kg Mehl" };
  assert.equal(item(flour), "0,75 kg Mehl");
  assert.equal(item({ menge: 4, einheit: null, name: "Eier", originaltext: "4 Eier" }), "6 Eier");
  const salt = { menge: null, einheit: "nach Geschmack", name: "Salz", originaltext: "Salz nach Geschmack" };
  assert.equal(item(salt), "Salz nach Geschmack");
  const onions = { menge: null, einheit: null, name: null, originaltext: "2-3 Zwiebeln" };
  assert.equal(item(onions), "2-3 Zwiebeln");
  assert.deepEqual([flour, salt, onions].map(hasFixedAmount), [false, false, true]);
});

test("the search covers titles, ingredients and tags, ignores accents and sorts", () => {
  const soup = recipe("Kürbissuppe", [{ originaltext: "1 Hokkaido", name: null }], ["Herbst"]);
  const cake = recipe("Käsekuchen", [{ originaltext: "500 g Quark", name: "Quark" }]);
  const found = (query) => findRecipes([soup, cake], query, "de").map(({ titel }) => titel);
  assert.deepEqual(found(""), ["Käsekuchen", "Kürbissuppe"]);
  assert.deepEqual(found("KURBIS"), ["Kürbissuppe"]);
  assert.deepEqual(found("suppe hokk"), ["Kürbissuppe"]);
  assert.deepEqual(found("herbst"), ["Kürbissuppe"]);
  assert.deepEqual(found("suppe quark"), []);
});

test("the presets come first, then the user's own categories, each only once", () => {
  const own = ["Vegan", "suppe", "Grillen", "vegan"];
  assert.deepEqual(allCategories(["Vorspeise", "Suppe"], own, "de"), ["Vorspeise", "Suppe", "Grillen", "vegan"]);
});

test("only categories that have a recipe can be used as a filter", () => {
  const recipes = [recipe("Kürbissuppe", [], ["Vorspeise", "SUPPE"]), recipe("Steak", [], ["Grillen"]), recipe("Brot")];
  const used = usedCategories(["Vorspeise", "Suppe", "Salat"], recipes, "de");
  assert.deepEqual(used, ["Vorspeise", "Suppe", "Grillen"]);
  assert.deepEqual(usedCategories(["Suppe"], [recipe("Brot")], "de"), []);
});

test("a typed category takes the spelling of a known one and is chosen only once", () => {
  assert.deepEqual(addCategory([], " getrank ", ["Getränk"]), ["Getränk"]);
  assert.deepEqual(addCategory(["Suppe"], "Für  Gäste", ["Suppe"]), ["Suppe", "Für Gäste"]);
  assert.deepEqual(addCategory(["Suppe"], "suppe", ["Suppe"]), ["Suppe"]);
  assert.deepEqual(addCategory(["Suppe"], "  ", ["Suppe"]), ["Suppe"]);
});

test("choosing a category again removes it, in whatever spelling it was saved", () => {
  assert.deepEqual(toggleCategory(["Suppe"], "Salat"), ["Suppe", "Salat"]);
  assert.deepEqual(toggleCategory(["suppe", "Salat"], "Suppe"), ["Salat"]);
});

test("every preset category has a name in every language", () => {
  for (const name of readdirSync(new URL("strings/", WWW))) {
    const strings = JSON.parse(read(`strings/${name}`));
    const names = presetCategories((key) => strings[key]);
    assert.ok(names.every(Boolean), name);
    assert.equal(allCategories(names, [], "en").length, names.length, name);
    assert.equal(names.length, Object.keys(strings).filter((key) => key.startsWith("category_")).length, name);
  }
});

test("the picture follows the last part of a compound", () => {
  assert.equal(illustrate(recipe("Nudelsalat")).icon, "salad");
  assert.equal(illustrate(recipe("Omas Kürbissuppe")).icon, "soup");
  assert.equal(illustrate(recipe("Omelett")).icon, "silverware");
});

test("photo addresses stay the same for hours, so that photos are not loaded again", async (context) => {
  context.mock.timers.enable({ apis: ["Date"], now: 0 });
  const { photoKeeper } = await load("photo.js");
  const keep = photoKeeper();
  const signed = (bild, tile) => keep({ bild, bild_urls: { tile } }).bild_urls.tile;
  assert.equal(signed("a", "first"), "first");
  assert.equal(signed("a", "second"), "first");
  assert.equal(signed("b", "other"), "other");
  context.mock.timers.tick(13 * 60 * 60 * 1000);
  assert.equal(signed("a", "third"), "third");
  assert.deepEqual(keep({ bild: null }), { bild: null });
});

test("a link is found in whatever was pasted", () => {
  const url = "https://www.chefkoch.de/rezepte/1/Suppe.html";
  assert.equal(linkIn(` ${url}\n`), url);
  assert.equal(linkIn(`Schau mal, lecker: ${url} Gruß`), url);
  assert.equal(linkIn("chefkoch.de/rezepte/1"), "https://chefkoch.de/rezepte/1");
  for (const text of ["", "Nudeln mit Soße", "javascript:alert(1)", "https://"]) assert.equal(linkIn(text), "", text);
});

test("steps and sources are cleaned up", () => {
  assert.deepEqual(toLines(" Kochen \n\n Essen\n"), ["Kochen", "Essen"]);
  assert.equal(siteOf("https://www.chefkoch.de/rezepte/1"), "chefkoch.de");
});

test("every language has the same texts with the same placeholders", () => {
  const shape = (name) =>
    Object.entries(JSON.parse(read(`strings/${name}`)))
      .map(([key, text]) => [key, (text.match(/\{\w+\}/g) ?? []).sort().join()].join(" "))
      .sort();
  for (const name of readdirSync(new URL("strings/", WWW))) assert.deepEqual(shape(name), shape("en.json"), name);
});

test("no component property replaces a DOM method such as remove(), which Lit calls to take an element away", () => {
  const taken = ["remove", "before", "after", "append", "prepend", "replaceWith", "click", "focus", "blur", "animate"];
  for (const name of ["panel.js", "recipe-form.js", "ingredient-list.js"]) {
    const block = /static properties = \{([\s\S]*?)\n {2}\};/.exec(read(name))[1];
    const properties = [...block.matchAll(/^ {4}(\w+):/gm)].map(([, property]) => property);
    assert.ok(properties.length);
    assert.deepEqual(
      properties.filter((property) => taken.includes(property)),
      [],
      name
    );
  }
});

test("an update loaded into an open tab does not register a component twice", async () => {
  const known = new Map();
  globalThis.customElements = {
    get: (name) => known.get(name),
    define: (name, component) => {
      assert.ok(!known.has(name));
      known.set(name, component);
    },
  };
  const { define } = await load("define.js");
  define("recipe-test", "old");
  define("recipe-test", "new");
  assert.equal(known.get("recipe-test"), "old");
  for (const name of ["panel.js", "recipe-form.js", "ingredient-list.js"]) {
    assert.ok(!read(name).includes("customElements.define"), name);
  }
});

test("errors are shown in the user's language, or in English without a translation", async () => {
  const { translateError } = await load("errors.js");
  const texts = { "component.recipe_collection.exceptions.gone.message": "Weg: {id}" };
  const hass = {
    loadBackendTranslation: async () => (key, values) => texts[key]?.replace("{id}", values.id) ?? "",
  };
  const error = { message: "Gone", translation_domain: "recipe_collection", translation_key: "gone" };
  const translated = await translateError(hass, { ...error, translation_placeholders: { id: 7 } });
  assert.deepEqual([translated.message, translated.translation_key], ["Weg: 7", "gone"]);
  assert.equal((await translateError(hass, { ...error, translation_key: "other" })).message, "Gone");
  assert.equal((await translateError({}, error)).message, "Gone");
  assert.equal((await translateError(hass, new Error("Lost"))).message, "Lost");
});

test("a link in the sidebar asks before it throws away unsaved changes", async () => {
  const { guardLinks } = await load("leave-guard.js");
  const listeners = {};
  const went = [];
  globalThis.window = {
    addEventListener: (type, call) => (listeners[type] = call),
    removeEventListener: (type) => delete listeners[type],
    dispatchEvent: () => {},
  };
  globalThis.location = { origin: "http://ha" };
  globalThis.history = { pushState: (_state, _title, url) => went.push(url) };
  let dirty = true;
  const questions = [];
  const end = guardLinks(
    () => dirty,
    (leave) => questions.push(leave)
  );
  /** Return whether the click was kept from Home Assistant. */
  const click = (link, keys = {}) => {
    let stopped = false;
    const path = [{ localName: "span" }, { localName: "a", target: "", ...link }];
    const stop = () => (stopped = true);
    listeners.click({ button: 0, composedPath: () => path, preventDefault: stop, stopImmediatePropagation: stop, ...keys });
    return stopped;
  };

  assert.ok(click({ href: "http://ha/energy" }));
  assert.deepEqual(went, []);
  questions[0]();
  assert.deepEqual(went, ["http://ha/energy"]);

  assert.ok(!click({ href: "http://ha/energy" }, { ctrlKey: true }));
  assert.ok(!click({ href: "https://www.chefkoch.de/", target: "_blank" }));
  assert.ok(!click({ href: "" }));
  dirty = false;
  assert.ok(!click({ href: "http://ha/energy" }));
  assert.equal(questions.length, 1);
  end();
  assert.deepEqual(listeners, {});
});
