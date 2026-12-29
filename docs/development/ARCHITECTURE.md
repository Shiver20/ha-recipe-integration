# Architecture Overview

This document describes the technical architecture of the Recipe Collection custom component for Home Assistant.

## Directory Structure

```text
custom_components/recipe_collection/
├── __init__.py              # Registers commands and files, loads the recipes, shows the page
├── api/                     # Downloads, without Home Assistant
│   └── client.py            # RecipePageClient, for public addresses only
├── config_flow.py           # Config flow entry point
├── config_flow_handler/     # Setup with one confirmation, and the options
├── const.py                 # The domain
├── data.py                  # Type of the config entry and its runtime data
├── diagnostics.py           # Versions and the number of recipes, never their content
├── frontend/                # The recipe page
│   ├── panel.py             # Serves the files and adds the page to the sidebar
│   └── www/                 # JavaScript, texts and the vendored Lit
├── logic/                   # Data model and import, without Home Assistant
│   ├── ingredient_text.py   # Splits "2 Dose/n Kokosmilch" into amount, unit and name
│   ├── recipe.py            # Recipe and Ingredient
│   └── recipe_page.py       # Finds the recipe in a web page
├── manifest.json            # Integration metadata
├── storage/                 # Persistence
│   ├── images.py            # Shrinks, writes and deletes the photos
│   └── recipes.py           # RecipeCollectionStorage on Home Assistant's Store
├── translations/            # Localization files
│   ├── de.json              # German translations
│   └── en.json              # English translations
└── web_api/                 # What the recipe page calls
    ├── entry.py             # Finds the loaded entry or answers with an error
    ├── images.py            # Views to upload and show photos, and their signed addresses
    ├── link_import.py       # Command to read a recipe from a link
    ├── recipes.py           # Commands for recipes
    └── shopping_list.py     # Commands for the chosen to-do list
```

The full set of permitted packages is in [`AGENTS.md`](../../AGENTS.md); the ones missing here, such as
`coordinator/`, are created when something needs them.

## Core Components

### Data model

**Directory:** `logic/`

`Recipe` and `Ingredient` are immutable dataclasses whose field names are the ones in [the plan](../PLAN.md).
`from_dict()` and `as_dict()` convert to the JSON form that both the file and the WebSocket API use, so there is one
shape to learn. Only an ingredient's `originaltext` is certain to exist.

### Storage

**Directory:** `storage/`

`RecipeCollectionStorage` holds every recipe in memory and is the config entry's `runtime_data`. It assigns the ID and
the timestamps, and writes the whole collection to `.storage/recipe_collection.recipes` on each change, before the
caller gets its answer. Home Assistant's `Store` only logs a failed write. A small subclass raises
`RecipeNotSavedError` instead, and the recipes in memory change only after the write, so memory and disk agree. One
lock keeps two changes from overwriting each other.

A photo becomes two JPEG files in `<config>/recipe_collection/images`, one for the tile and one for the recipe, and the
recipe's `bild` holds their ID. Only pixels are copied, so no metadata survives. A new photo gets a new ID, and the old
files are deleted once the recipe refers to the new ones.

A JPEG is decoded at a reduced size, because a large one would take hundreds of megabytes in full. PNG and WebP cannot be
read that way, so their limit is 25 megapixels instead of 50.

Removing the config entry leaves the files in place. Adding the integration again brings the recipes back.

### WebSocket commands

**Directory:** `web_api/`

| Command                            | Payload               | Result            |
| ---------------------------------- | --------------------- | ----------------- |
| `recipe_collection/recipes/list`   | —                     | every recipe      |
| `recipe_collection/recipes/get`    | `recipe_id`           | the recipe        |
| `recipe_collection/recipes/create` | `recipe`              | the new recipe    |
| `recipe_collection/recipes/update` | `recipe_id`, `recipe` | the stored recipe |
| `recipe_collection/recipes/delete` | `recipe_id`           | nothing           |

An update replaces the fields it names and keeps the others. The schemas refuse the fields the integration owns: `id`,
`bild` and the timestamps. Every signed-in user may call every command. The commands are registered in
`async_setup()`, because Home Assistant cannot unregister them; without a loaded entry they answer `not_found`.

| Command                               | Payload | Result                                                        |
| ------------------------------------- | ------- | ------------------------------------------------------------- |
| `recipe_collection/shopping_list/get` | —       | `name` of the chosen list, or null                            |
| `recipe_collection/shopping_list/add` | `items` | `added`, how many arrived, and `error`, what stopped the rest |

The items go through the `todo.add_item` action in the name of the user, so that user's permissions apply. A to-do list
takes one item at a time, which is why a failure can leave some of them on it.

### Import from a link

| Command                    | Payload | Result                                                                       |
| -------------------------- | ------- | ---------------------------------------------------------------------------- |
| `recipe_collection/import` | `url`   | `recipe`, `image` as JPEG in Base64 or null, and `image_failed` if it failed |

The command stores nothing. The form is filled with the result, and saving takes the same path as for a recipe entered
by hand.

1. `api/` downloads the page. `RecipePageClient` checks the IP address whenever a connection is opened, so redirects and
   names cannot lead into the home network. Time, size and the number of redirects are limited.
2. `logic/recipe_page.py` finds the recipe with `recipe-scrapers` and removes what Chefkoch adds to its texts.
3. A link to Chefkoch can carry a number of portions. The recipe data of such a page names those portions but keeps the
   original amounts, so the page is downloaded without them and the amounts are converted here. If one amount is not a
   clear number, the recipe keeps its original portions.
4. `logic/ingredient_text.py` splits each ingredient. If an amount is not one clear number, only `originaltext` is set.
5. `api/` downloads the photo, and `storage/` shrinks it. A recipe whose photo fails still arrives.

A failure reaches the page as a translation key, `import_` and the reason, for which the page has its own text.

### Photos over HTTP

| Request                                               | Purpose                                          |
| ----------------------------------------------------- | ------------------------------------------------ |
| `POST /api/recipe_collection/recipes/<id>/photo`      | Set the photo; the body is the file, up to 16 MB |
| `DELETE /api/recipe_collection/recipes/<id>/photo`    | Remove the photo                                 |
| `GET /api/recipe_collection/images/<image id>/<size>` | The file; the size is `tile` or `full`           |

All need a login. An `<img>` element cannot send one, so every recipe with a photo carries `bild_urls`, addresses signed
for the user's session and valid for 24 hours. The page keeps them for 12 hours, because a new signature would make the
browser load the photo again.

### Recipe page

**Directory:** `frontend/`

`panel.py` serves `www/` and registers the page as a custom panel, which Home Assistant loads as the element
`recipe-collection-panel`. The files are served in `async_setup()`, because Home Assistant cannot take a path back;
the panel comes and goes with the config entry. The address contains a hash of the files, so browsers may cache them
and still load a new version at once.

| File                      | Purpose                                                       |
| ------------------------- | ------------------------------------------------------------- |
| `panel.js`                | List, search and recipe; the only file that sends commands    |
| `recipe-form.js`          | The form; reports to the panel through `onSave` and the like  |
| `ingredient-list.js`      | Portions, checkboxes and the button for the shopping list     |
| `leave-guard.js`          | Asks before a link or closing the tab discards the form       |
| `errors.js`               | Finds the translation of an error                             |
| `define.js`               | Registers a component, unless an older version is in the tab  |
| `ingredients.js`          | Reads, shows and converts amounts, without any interface      |
| `photo.js`                | Turns the chosen file into a JPEG, and keeps signed addresses |
| `recipes.js`              | Search, and the picture for a recipe without a photo          |
| `categories.js`           | The categories the page offers, and which recipes use         |
| `strings/<language>.json` | Texts of the page, and the title in the sidebar               |
| `vendor/`                 | Lit 3.3.3, unchanged except for its source map reference      |

There is no build step: the browser loads the files as they are. The texts are not in `translations/`, because
hassfest accepts no keys of our own there. A component property must never carry the name of a DOM method: Lit calls
`remove()` on the form when the user leaves it, and a property of that name would run instead.

Categories are stored as plain text in the field `tags`. The ones the page always offers come from its texts, in the
language of the user who chooses them; whatever else is in `tags` counts as the household's own category.

Home Assistant answers with errors in English and names the translation, which `errors.js` looks up in
`translations/`. The back button cannot be stopped: browsers call the listeners on `window` in the order they were
added, and Home Assistant's comes first. The panel therefore keeps the form when its route changes, and adds the
address of the form again.

## Data Flow

```text
Recipe page ──WebSocket──▶ web_api/ ──▶ storage/ ──▶ .storage/recipe_collection.recipes
                               │           │
                               ▼           ▼
   recipe site ◀── api/ ◀── import ──▶  logic/
```

There are no entities, and therefore no coordinator. The first entity brings one, which reads from `storage/`.

## AI Agent Context

Agent-facing content is layered so each piece is loaded only when it is relevant:

| Layer                             | Loaded                      | Contains                                          |
| --------------------------------- | --------------------------- | ------------------------------------------------- |
| `AGENTS.md`                       | always                      | project identity, workflow rules, validation loop |
| `.agents/instructions/*.md`       | per touched file            | passive style rules for one file type             |
| `.agents/skills/*/SKILL.md`       | when a task matches         | active procedures for a specific kind of work     |
| `docs/development/`, `docs/user/` | when a human or agent reads | explanations, decisions, guides — this document   |

Style rules belong in `.agents/instructions/`, procedures belong in a skill, explanations belong in `docs/`.

One copy of each instruction file serves two agents: GitHub Copilot and VS Code match its `applyTo` glob string,
Claude Code matches the same patterns via `paths` (a YAML list, one pattern per item) and reaches the same files
through the `.claude/rules/instructions` symlink. Codex and OpenCode have no comparable file-triggered mechanism —
their nested `AGENTS.md` support keys off the working directory or the files read, not on file-type patterns — so
they rely on the root `AGENTS.md` plus the pointers each skill carries.

The skill catalogue, the symlink layout that makes one directory work for every agent vendor, and the rules for writing
a new skill are documented in [`.agents/skills/README.md`](../../.agents/skills/README.md).

For working with AI coding agents in this repository, see [`AI_AGENTS.md`](./AI_AGENTS.md).

## Key Design Decisions

Architectural and design decisions made during development are records in [decisions/](decisions/README.md).

## Extension Points

To add new functionality:

### Adding a WebSocket Command

1. Write the handler in `web_api/` with `_recipe_command`, which hands it the storage and turns a missing recipe into
   an error
2. Add it to `async_register_commands()`
3. Test it through `hass_ws_client`

### Moving code into a library

Nothing here has to be a separate package from the start. When it should be — Home Assistant Core accepts only
integrations whose device and service communication is a PyPI library, and two integrations may want the same
computation — `api/` and `logic/` move out as they are: neither imports Home Assistant, and `logic/` classes carry no
class prefix to rename. The integration then lists the library in `manifest.json` → `requirements` and imports it in
place of the package.

### Changing the Data Model

1. Change the dataclass in `logic/recipe.py`; a new field needs a default, because stored recipes lack it
2. Accept it in the schemas in `web_api/recipes.py`, unless the integration owns it
3. Renaming or removing a field needs a migration of the stored file

## Testing Strategy

- **Data model and import:** plain functions, without Home Assistant; the Chefkoch page in `tests/fixtures/` is
  written by hand in the structure of the site, because real pages are under copyright
- **Downloads:** against a server on the same computer, never the internet
- **Commands:** through a real WebSocket connection, with the storage replaced by the `hass` fixture
- **Persistence:** two Home Assistant instances, one after the other, on the same directory
- **Page:** its functions in Node.js through `tests/frontend/page.test.mjs`; layout and clicks have no automated test

Tests mirror the source structure under `tests/`.

## Dependencies

The integration needs Home Assistant 2026.12 or newer and `recipe-scrapers`, pinned to the same version in
`manifest.json` and `requirements.txt`. Development dependencies are in
`requirements_dev.txt` and `requirements_test.txt`.
