import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";

const WWW = new URL("../../custom_components/recipe_collection/frontend/www/", import.meta.url);
const load = (name) => import(new URL(name, WWW));
const read = (name) => readFileSync(new URL(name, WWW), "utf8");

const { amountText, emptyRow, fromRow, isEmptyRow, parseAmount, toRow } = await load("ingredients.js");
const { findRecipes, illustrate, siteOf, toLines } = await load("recipes.js");

const recipe = (titel, zutaten = [], tags = []) => ({ id: titel, titel, zutaten, tags });

test("amounts are read the way people write them", () => {
  const amounts = { 4: 4, "1,5": 1.5, 1.5: 1.5, "1/2": 0.5, "1 1/2": 1.5, "½": 0.5, "1½": 1.5, " 2 ": 2, "": null };
  for (const [text, expected] of Object.entries(amounts)) assert.equal(parseAmount(text), expected, text);
  for (const text of ["viel", "-1", "1/0", "2-3", "1,2,3"]) assert.ok(Number.isNaN(parseAmount(text)), text);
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

test("the picture follows the last part of a compound", () => {
  assert.equal(illustrate(recipe("Nudelsalat")).icon, "salad");
  assert.equal(illustrate(recipe("Omas Kürbissuppe")).icon, "soup");
  assert.equal(illustrate(recipe("Omelett")).icon, "silverware");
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
  for (const name of ["panel.js", "recipe-form.js"]) {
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
