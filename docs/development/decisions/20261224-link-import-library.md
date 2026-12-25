---
id: 20261224-link-import-library
status: accepted
rule: AGENTS.md
---

# Read recipe pages with recipe-scrapers, and download them with an own client

## Context

A recipe can be imported from a link, first of all from Chefkoch. Two things have to happen: download the page, and find
the recipe in it. The address comes from any signed-in user, and Home Assistant sits inside the home network. Without a
guard, a link could make it talk to the router, a camera, or itself, also through a redirect or a name that resolves to
an internal address.

## Decision

`recipe-scrapers` finds the recipe. It is maintained, MIT-licensed, and reads the standard recipe data that most
recipe sites publish, so other sites work without extra code. It only gets the text of the page.

The download is our own small client in `api/`. It checks the address at the moment a connection is opened, which covers
every redirect and every name. Home Assistant's shared session only refuses redirects to the computer itself, not to the
rest of the home network.

What Chefkoch adds to its texts is removed in `logic/recipe_page.py`, and amounts are split in
`logic/ingredient_text.py`. The result fills the form and is stored only when the user saves it.

## Consequences

- `recipe-scrapers` brings about ten further packages, among them `rdflib` and `extruct`. The first start after
  the installation takes longer.
- Every address a user enters has to go through `RecipePageClient`.
- Pages that need a login or JavaScript, or that refuse automated requests, cannot be imported. The client does not
  pretend to be a browser.
- When Chefkoch changes its pages, a new version of the library or a change in `logic/recipe_page.py` is needed.
