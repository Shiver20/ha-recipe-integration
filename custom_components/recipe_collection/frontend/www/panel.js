import { allCategories, hasCategory, presetCategories, usedCategories } from "./categories.js";
import { define } from "./define.js";
import { translateError } from "./errors.js";
import { icon } from "./icons.js";
import "./ingredient-list.js";
import { fromBase64, photoKeeper } from "./photo.js";
import "./recipe-form.js";
import { findRecipes, illustrate, siteOf } from "./recipes.js";
import { loadStrings } from "./strings.js";
import { styles } from "./styles.js";
import { LitElement, css, html, nothing } from "./vendor/lit-core.min.js";

const API = "recipe_collection/recipes";
const SHOPPING_API = "recipe_collection/shopping_list";

const languageOf = (hass) => hass.locale?.language ?? hass.language;

/** Home Assistant replaces `hass` on every state change; only these parts change what the page shows. */
const looksDifferent = (hass, before) =>
  !before ||
  languageOf(hass) !== languageOf(before) ||
  hass.themes?.darkMode !== before.themes?.darkMode ||
  hass.dockedSidebar !== before.dockedSidebar;

/** The recipe page: every recipe as a tile, one recipe in full, and the form. */
class RecipeCollectionPanel extends LitElement {
  static properties = {
    hass: { attribute: false, hasChanged: looksDifferent },
    narrow: { type: Boolean },
    route: { attribute: false, hasChanged: (route, before) => route?.path !== before?.path },
    _t: { state: true },
    _recipes: { state: true },
    _shoppingList: { state: true },
    _error: { state: true },
    _query: { state: true },
    _category: { state: true },
  };

  constructor() {
    super();
    this._query = "";
    this._listScroll = 0;
    this._keepPhoto = photoKeeper();
  }

  get _view() {
    const [page, id, action] = (this.route?.path ?? "").split("/").filter(Boolean);
    if (page === "new") return { name: "form" };
    if (page === "recipe" && id) return { name: action === "edit" ? "form" : "recipe", id };
    return { name: "list" };
  }

  connectedCallback() {
    super.connectedCallback();
    if (this.hasUpdated) this._load();
  }

  /**
   * Keep the form when the back button would throw away unsaved changes, and ask.
   *
   * Home Assistant has left the address of the form by now, so it is added again. Going back once more then leaves.
   */
  _holdForm(before) {
    const form = this.renderRoot.querySelector("recipe-collection-form");
    const confirmed = this._leaving;
    this._leaving = false;
    if (confirmed || !form?.unsaved) return;
    this.route = before;
    this._goTo(this._url(before.path));
    form.askToLeave(() => history.back());
  }

  willUpdate(changed) {
    if (changed.get("route")) this._holdForm(changed.get("route"));
    if (changed.has("hass")) {
      this.style.colorScheme = this.hass.themes?.darkMode ? "dark" : "light";
      const language = languageOf(this.hass);
      if (language !== this._language) {
        this._language = language;
        loadStrings(language).then((t) => {
          if (language === this._language) this._t = t;
        });
      }
      if (!changed.get("hass")) this._load();
    } else if (changed.has("route") && this._view.name === "list") {
      this._load();
    }
  }

  updated(changed) {
    if (changed.has("route") && changed.get("route")?.path !== this.route?.path) {
      window.scrollTo(0, this._view.name === "list" ? this._listScroll : 0);
    }
  }

  async _call(message) {
    try {
      return await this.hass.callWS(message);
    } catch (error) {
      throw await translateError(this.hass, error);
    }
  }

  async _load() {
    this._error = undefined;
    this._loadShoppingList();
    try {
      this._recipes = (await this._call({ type: `${API}/list` })).map(this._keepPhoto);
    } catch (error) {
      this._error = error.message;
    }
  }

  /** Without its name the page still shows recipes, so a failure only hides the shopping list. */
  async _loadShoppingList() {
    try {
      this._shoppingList = (await this.hass.callWS({ type: `${SHOPPING_API}/get` })).name;
    } catch {
      this._shoppingList = undefined;
    }
  }

  async _save(id, fields) {
    const message = id ? { type: `${API}/update`, recipe_id: id } : { type: `${API}/create` };
    const saved = await this._call({ ...message, recipe: fields });
    this._replace(saved);
    return saved;
  }

  async _savePhoto(id, photo) {
    const response = await this.hass.fetchWithAuth(`/api/recipe_collection/recipes/${id}/photo`, {
      method: photo ? "POST" : "DELETE",
      body: photo,
    });
    const answer = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw await translateError(this.hass, {
        message: answer.message ?? `HTTP ${response.status}`,
        translation_domain: "recipe_collection",
        translation_key: answer.code,
      });
    }
    this._replace(answer);
  }

  async _import(url) {
    const answer = await this._call({ type: "recipe_collection/import", url });
    return {
      recipe: answer.recipe,
      photo: answer.image ? fromBase64(answer.image) : undefined,
      imageFailed: answer.image_failed,
    };
  }

  async _addToList(items) {
    const { added, error } = await this._call({ type: `${SHOPPING_API}/add`, items });
    return { added, error: error && (await translateError(this.hass, error)).message };
  }

  _replace(saved) {
    this._recipes = [...this._recipes.filter((recipe) => recipe.id !== saved.id), this._keepPhoto(saved)];
  }

  async _remove(id) {
    await this._call({ type: `${API}/delete`, recipe_id: id });
    this._recipes = this._recipes.filter((recipe) => recipe.id !== id);
    this._navigate("", { replace: true });
  }

  _url(path) {
    return `${this.route?.prefix ?? ""}${path}`;
  }

  _navigate(path, { replace = false } = {}) {
    if (this._view.name === "list") this._listScroll = window.scrollY;
    this._leaving = true;
    this._goTo(this._url(path), replace);
  }

  _goTo(address, replace = false) {
    history[replace ? "replaceState" : "pushState"](null, "", address);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace } }));
  }

  _link(path) {
    return (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.button) return;
      event.preventDefault();
      event.stopPropagation();
      this._navigate(path);
    };
  }

  render() {
    const t = this._t;
    if (!t) return nothing;
    if (this._error && !this._recipes) {
      return this._message(t("load_failed"), this._error, html`<button @click=${this._load}>${t("retry")}</button>`);
    }
    if (!this._recipes) return html`<p class="message muted" role="status">${t("loading")}</p>`;

    const { name, id } = this._view;
    const recipe = id && this._recipes.find((candidate) => candidate.id === id);
    if (id && !recipe) return this._message(t("not_found"), "", this._backLink(t("back")));
    if (name === "list") return this._list();
    if (name === "recipe") return this._recipe(recipe);
    return html`<recipe-collection-form
      .recipe=${recipe}
      .t=${t}
      .language=${this._language}
      .categories=${this._allCategories()}
      .onImport=${(url) => this._import(url)}
      .onSave=${(savedId, fields) => this._save(savedId, fields)}
      .onSavePhoto=${(savedId, photo) => this._savePhoto(savedId, photo)}
      .onDone=${(savedId) => this._navigate(`/recipe/${savedId}`, { replace: true })}
      .onDelete=${() => this._remove(id)}
      .onClose=${() => this._navigate(id ? `/recipe/${id}` : "", { replace: true })}
    ></recipe-collection-form>`;
  }

  _message(title, detail, action) {
    return html`<div class="message" role="status">
      <h1>${title}</h1>
      ${detail ? html`<p class="muted">${detail}</p>` : nothing} ${action}
    </div>`;
  }

  _backLink(label) {
    return html`<a class="button" href=${this._url("")} @click=${this._link("")}>${label}</a>`;
  }

  _newLink() {
    return html`<a class="button primary" href=${this._url("/new")} @click=${this._link("/new")}>
      ${icon("plus")}${this._t("new")}
    </a>`;
  }

  _allCategories() {
    const own = this._recipes.flatMap((recipe) => recipe.tags);
    return allCategories(presetCategories(this._t), own, this._language);
  }

  /** `category` is undefined for all recipes, which is also what a chosen one becomes once no recipe has it. */
  _filter(categories, category) {
    const chip = (label, value) =>
      html`<button
        class="chip ${value === category ? "primary" : ""}"
        aria-pressed=${value === category}
        @click=${() => (this._category = value)}
      >
        ${label}
      </button>`;
    return html`<div class="chips filter" role="group" aria-label=${this._t("categories")}>
      ${chip(this._t("all_categories"))} ${categories.map((name) => chip(name, name))}
    </div>`;
  }

  _list() {
    const t = this._t;
    const categories = usedCategories(presetCategories(t), this._recipes, this._language);
    const category = categories.find((name) => name === this._category);
    const inCategory = category ? this._recipes.filter(({ tags }) => hasCategory(tags, category)) : this._recipes;
    const found = findRecipes(inCategory, this._query, this._language);
    return html`
      <header>
        ${
          this.narrow || this.hass.dockedSidebar === "always_hidden"
            ? html`<button class="round" aria-label=${t("menu")} @click=${this._toggleMenu}>${icon("menu")}</button>`
            : nothing
        }
        <h1>${t("sidebar_title")}</h1>
        ${this._newLink()}
      </header>
      <main>
        ${
          this._recipes.length
            ? html`<div class="search">
                  ${icon("magnify")}
                  <input
                    type="search"
                    aria-label=${t("search")}
                    placeholder=${t("search")}
                    enterkeyhint="search"
                    .value=${this._query}
                    @input=${(event) => (this._query = event.target.value)}
                  />
                </div>
                ${categories.length ? this._filter(categories, category) : nothing}
                ${
                  found.length
                    ? html`<ul class="tiles">
                        ${found.map((recipe) => html`<li>${this._tile(recipe)}</li>`)}
                      </ul>`
                    : html`<p class="message muted" role="status">
                        ${t(category ? "no_match_in" : "no_match", { query: this._query, category })}
                      </p>`
                }`
            : this._message(t("empty"), t("empty_hint"), nothing)
        }
      </main>
    `;
  }

  _tile(recipe) {
    const path = `/recipe/${recipe.id}`;
    return html`<a class="tile" href=${this._url(path)} @click=${this._link(path)}>
      ${this._picture(recipe, "tile")}
      <span class="caption">
        <strong>${recipe.titel}</strong>
        ${
          recipe.zeit_minuten
            ? html`<span class="muted">${this._t("minutes", { count: recipe.zeit_minuten })}</span>`
            : nothing
        }
      </span>
    </a>`;
  }

  _recipe(recipe) {
    const t = this._t;
    const edit = `/recipe/${recipe.id}/edit`;
    return html`<article>
      <div class="top">
        ${this._picture(recipe, "full")}
        <a class="button round back" aria-label=${t("back")} href=${this._url("")} @click=${this._link("")}>
          ${icon("arrowLeft")}
        </a>
      </div>
      <div class="title">
        <div>
          <h1>${recipe.titel}</h1>
          ${this._facts(recipe)}
        </div>
        <a class="button round" aria-label=${t("edit")} href=${this._url(edit)} @click=${this._link(edit)}>
          ${icon("pencil")}
        </a>
      </div>
      ${recipe.beschreibung ? html`<p class="description">${recipe.beschreibung}</p>` : nothing}
      <div class="columns">
        ${
          recipe.zutaten.length
            ? html`<recipe-collection-ingredients
                .recipe=${recipe}
                .t=${t}
                .language=${this._language}
                .list=${this._shoppingList}
                .isAdmin=${Boolean(this.hass.user?.is_admin)}
                .onAdd=${(items) => this._addToList(items)}
              ></recipe-collection-ingredients>`
            : nothing
        }
        ${
          recipe.schritte.length
            ? html`<section>
                <h2>${t("steps")}</h2>
                <ol>
                  ${recipe.schritte.map((step) => html`<li>${step}</li>`)}
                </ol>
              </section>`
            : nothing
        }
      </div>
    </article>`;
  }

  /** The photo covers the icon, which shows again when the photo cannot be loaded. */
  _picture(recipe, size) {
    const { icon: name, color } = illustrate(recipe);
    return html`<span class="picture ${recipe.bild_urls ? "photo" : ""}" style="--dish: ${color}">
      ${icon(name)}
      ${
        recipe.bild_urls
          ? html`<img
              src=${recipe.bild_urls[size]}
              alt=""
              loading="lazy"
              decoding="async"
              @load=${(event) => (event.target.hidden = false)}
              @error=${(event) => (event.target.hidden = true)}
            />`
          : nothing
      }
    </span>`;
  }

  _facts(recipe) {
    const t = this._t;
    const facts = [];
    if (recipe.zeit_minuten) facts.push(t("minutes", { count: recipe.zeit_minuten }));
    if (recipe.portionen && !recipe.zutaten.length) facts.push(t("portions_count", { count: recipe.portionen }));
    if (recipe.tags.length) facts.push(recipe.tags.join(", "));
    if (recipe.quelle_url) {
      const link = html`<a href=${recipe.quelle_url} target="_blank" rel="noopener noreferrer"
        >${siteOf(recipe.quelle_url)}</a
      >`;
      facts.push(html`${t("source")}: ${link}`);
    }
    return html`<p class="muted">${facts.map((fact, index) => html`${index ? " · " : ""}${fact}`)}</p>`;
  }

  _toggleMenu() {
    this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
  }

  static styles = [
    styles,
    css`
      :host {
        display: block;
        min-height: 100%;
        background: var(--primary-background-color);
        container-type: inline-size;
      }
      header,
      main {
        max-width: 1240px;
        margin: 0 auto;
        padding: 0 16px;
      }
      header {
        display: flex;
        align-items: center;
        gap: 8px;
        min-height: 72px;
      }
      header h1 {
        flex: 1;
      }
      main {
        display: grid;
        gap: 16px;
        padding-bottom: 32px;
      }
      .search {
        position: relative;
      }
      .search .icon {
        position: absolute;
        top: 10px;
        left: 12px;
        color: var(--secondary-text-color);
        pointer-events: none;
      }
      .search input {
        padding-left: 44px;
      }
      ul,
      ol {
        list-style: none;
      }
      .filter {
        flex-wrap: nowrap;
        margin: -4px -16px;
        padding: 4px 16px;
        overflow-x: auto;
        scrollbar-width: none;
      }
      .tiles {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
        gap: 12px;
      }
      .tile {
        display: flex;
        flex-direction: column;
        height: 100%;
        overflow: hidden;
        border: 1px solid var(--divider-color);
        border-radius: 14px;
        background: var(--card-background-color);
        text-decoration: none;
      }
      .picture {
        position: relative;
        display: grid;
        place-items: center;
        height: 96px;
        background: color-mix(in srgb, var(--dish) 20%, var(--card-background-color));
        color: color-mix(in srgb, var(--dish) 82%, var(--primary-text-color));
      }
      .picture img {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        object-fit: cover;
      }
      .picture > .icon {
        width: 34px;
        height: 34px;
      }
      .caption {
        display: grid;
        padding: 10px 12px 12px;
      }
      .caption strong {
        font-weight: 600;
        overflow-wrap: anywhere;
        hyphens: auto;
      }
      .caption .muted {
        font-size: 14px;
      }
      article {
        max-width: 960px;
        margin: 0 auto;
        padding-bottom: 40px;
      }
      .top {
        position: relative;
      }
      .top .picture {
        height: 150px;
        overflow: hidden;
      }
      .top .photo {
        height: 240px;
      }
      .top .picture > .icon {
        width: 56px;
        height: 56px;
      }
      .back {
        position: absolute;
        top: 12px;
        left: 12px;
        background: var(--card-background-color);
        color: var(--primary-text-color);
      }
      .title {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 12px;
        padding: 20px 16px 0;
      }
      .description {
        padding: 12px 16px 0;
        white-space: pre-line;
        overflow-wrap: anywhere;
      }
      .columns {
        display: grid;
        gap: 32px;
        padding: 24px 16px 0;
        overflow-wrap: anywhere;
      }
      .columns h2 {
        display: flex;
        align-items: center;
        min-height: 44px;
      }
      ol {
        counter-reset: step;
      }
      ol li {
        display: grid;
        grid-template-columns: 28px 1fr;
        padding: 10px 0;
        counter-increment: step;
      }
      ol li::before {
        content: counter(step) ".";
        color: var(--secondary-text-color);
        font-weight: 600;
      }
      .message {
        display: grid;
        justify-items: center;
        gap: 12px;
        padding: 64px 24px;
        text-align: center;
      }
      @container (min-width: 700px) {
        .filter {
          flex-wrap: wrap;
        }
        .tiles {
          grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
          gap: 16px;
        }
        article {
          padding: 24px 16px 40px;
        }
        .top .picture {
          height: 200px;
          border-radius: 14px;
        }
        .top .photo {
          height: 360px;
        }
        .columns:has(> * + *) {
          grid-template-columns: 2fr 3fr;
          gap: 48px;
        }
      }
    `,
  ];
}

define("recipe-collection-panel", RecipeCollectionPanel);
