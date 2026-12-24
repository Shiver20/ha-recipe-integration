import { define } from "./define.js";
import { icon } from "./icons.js";
import { amountText, hasFixedAmount, scale, shoppingItem } from "./ingredients.js";
import { styles } from "./styles.js";
import { LitElement, css, html, nothing } from "./vendor/lit-core.min.js";

const MAX_PORTIONS = 99;

/**
 * The ingredients of a recipe for any number of portions, to put on the shopping list.
 *
 * `list` is the name of the shopping list, null when none is chosen and undefined while unknown. `onAdd(items)` adds
 * the items and resolves to how many arrived, with the error that stopped the rest.
 */
class IngredientList extends LitElement {
  static properties = {
    recipe: { attribute: false },
    t: { attribute: false },
    language: { attribute: false },
    list: { attribute: false },
    isAdmin: { attribute: false },
    onAdd: { attribute: false },
    _portions: { state: true },
    _skipped: { state: true },
    _busy: { state: true },
    _added: { state: true },
    _error: { state: true },
  };

  willUpdate(changed) {
    const before = changed.get("recipe");
    if (!changed.has("recipe") || (before?.id === this.recipe.id && before.geaendert_am === this.recipe.geaendert_am)) {
      return;
    }
    this._portions = this.recipe.portionen;
    this._skipped = new Set();
    this._added = 0;
    this._error = undefined;
  }

  get _factor() {
    return this.recipe.portionen ? this._portions / this.recipe.portionen : 1;
  }

  render() {
    const { t, recipe } = this;
    return html`
      <div class="heading">
        <h2>${t("ingredients")}</h2>
        ${recipe.portionen ? this._stepper() : nothing}
      </div>
      <ul>
        ${recipe.zutaten.map((ingredient, index) => html`<li>${this._ingredient(ingredient, index)}</li>`)}
      </ul>
      ${this._shopping()}
    `;
  }

  _stepper() {
    const { t } = this;
    const step = (name, label, change, end) =>
      html`<button
        class="round"
        aria-label=${label}
        ?disabled=${this._busy || this._portions === end}
        @click=${() => this._change({ _portions: this._portions + change })}
      >
        ${icon(name)}
      </button>`;
    return html`<div class="stepper">
      ${step("minus", t("fewer_portions"), -1, 1)}
      <span aria-live="polite">${t("portions_count", { count: this._portions })}</span>
      ${step("plus", t("more_portions"), 1, MAX_PORTIONS)}
    </div>`;
  }

  _ingredient(ingredient, index) {
    const text = ingredient.name
      ? html`<span>${ingredient.name}</span
          ><strong>${amountText(scale(ingredient, this._factor), this.language)}</strong>`
      : html`<span>${ingredient.originaltext}</span>`;
    const note =
      this._factor !== 1 && hasFixedAmount(ingredient)
        ? html`<small class="muted">${this.t("not_scaled")}</small>`
        : nothing;
    if (!this.list) return html`<div class="line">${text}${note}</div>`;
    return html`<label class="line">
      <input
        type="checkbox"
        ?disabled=${this._busy}
        .checked=${!this._skipped.has(index)}
        @change=${(event) => this._toggle(index, event.target.checked)}
      />
      ${text}${note}
    </label>`;
  }

  _shopping() {
    const { t } = this;
    if (this.list === undefined) return nothing;
    if (this.list === null) {
      return html`<p class="muted">
        ${t("no_list")}
        ${
          this.isAdmin
            ? html`<a href="/config/integrations/integration/recipe_collection">${t("choose_list")}</a>`
            : t("ask_admin")
        }
      </p>`;
    }
    const count = this.recipe.zutaten.length - this._skipped.size;
    return html`
      ${this._error ? html`<p class="alert" role="alert">${t("add_failed")}: ${this._error}</p>` : nothing}
      <p class="done" role="status">${this._added ? t("added", { count: this._added, list: this.list }) : nothing}</p>
      ${
        this._added && !this._error
          ? nothing
          : html`<button class="primary" ?disabled=${this._busy || !count} @click=${this._add}>
              ${icon("cart")}${t("add_to_list", { count })}
            </button>`
      }
    `;
  }

  _change(values) {
    Object.assign(this, values);
    this._added = 0;
    this._error = undefined;
  }

  _toggle(index, checked) {
    const skipped = new Set(this._skipped);
    skipped[checked ? "delete" : "add"](index);
    this._change({ _skipped: skipped });
  }

  async _add() {
    const chosen = [...this.recipe.zutaten.keys()].filter((index) => !this._skipped.has(index));
    const items = chosen.map((index) => shoppingItem(scale(this.recipe.zutaten[index], this._factor), this.language));
    this._change({ _busy: true });
    try {
      const { added, error } = await this.onAdd(items);
      this._added = added;
      this._error = error ?? undefined;
      if (error) this._skipped = new Set([...this._skipped, ...chosen.slice(0, added)]);
    } catch (error) {
      this._error = error.message ?? String(error);
    } finally {
      this._busy = false;
    }
  }

  static styles = [
    styles,
    css`
      :host {
        display: block;
      }
      ul {
        list-style: none;
      }
      .heading {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0 16px;
        min-height: 44px;
      }
      .stepper {
        display: flex;
        align-items: center;
        gap: 4px;
      }
      .stepper button {
        border-color: var(--divider-color);
      }
      .stepper span {
        min-width: 104px;
        text-align: center;
      }
      li {
        border-bottom: 1px solid var(--divider-color);
      }
      .line {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0 12px;
        min-height: 44px;
        padding: 9px 0;
      }
      label.line {
        cursor: pointer;
      }
      .line span {
        flex: 1;
      }
      .line strong {
        max-width: 50%;
        font-weight: 600;
        text-align: end;
      }
      .line small {
        flex-basis: 100%;
      }
      label.line small {
        padding-left: 32px;
      }
      input[type="checkbox"] {
        width: 20px;
        min-height: 20px;
        height: 20px;
        margin: 0;
        accent-color: var(--primary-color);
        flex: none;
      }
      ul ~ * {
        margin-top: 16px;
      }
      .done {
        font-weight: 600;
      }
      .done:empty {
        margin: 0;
      }
      button.primary {
        width: 100%;
        padding: 8px 18px;
      }
    `,
  ];
}

define("recipe-collection-ingredients", IngredientList);
