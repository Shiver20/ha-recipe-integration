import { define } from "./define.js";
import { icon } from "./icons.js";
import { emptyRow, fromRow, isEmptyRow, parseAmount, toRow } from "./ingredients.js";
import { toLines } from "./recipes.js";
import { styles } from "./styles.js";
import { LitElement, css, html, nothing } from "./vendor/lit-core.min.js";

const blank = () => ({
  titel: "",
  beschreibung: "",
  portionen: "",
  zeit_minuten: "",
  schritte: "",
  quelle_url: "",
  rows: [emptyRow()],
});

const fieldsOf = (recipe, language) => ({
  titel: recipe.titel,
  beschreibung: recipe.beschreibung,
  portionen: recipe.portionen ?? "",
  zeit_minuten: recipe.zeit_minuten ?? "",
  schritte: recipe.schritte.join("\n"),
  quelle_url: recipe.quelle_url ?? "",
  rows: [...recipe.zutaten.map((ingredient) => toRow(ingredient, language)), emptyRow()],
});

/**
 * The form to add or edit a recipe.
 *
 * Calls `onSave(fields)` and `onDelete()`, whose rejections it shows, and `onClose()` when the user leaves without saving.
 */
class RecipeForm extends LitElement {
  static properties = {
    recipe: { attribute: false },
    t: { attribute: false },
    language: { attribute: false },
    onSave: { attribute: false },
    onDelete: { attribute: false },
    onClose: { attribute: false },
    _fields: { state: true },
    _busy: { state: true },
    _error: { state: true },
    _question: { state: true },
  };

  constructor() {
    super();
    this._fields = blank();
    this._dirty = false;
    this._busy = false;
  }

  willUpdate(changed) {
    if (changed.has("recipe") && this.recipe?.id !== changed.get("recipe")?.id) {
      this._fields = this.recipe ? fieldsOf(this.recipe, this.language) : blank();
      this._dirty = false;
    }
  }

  render() {
    const { t, recipe } = this;
    return html`
      <form @submit=${this._submit} @keydown=${this._keydown}>
        <h1>${recipe ? t("edit") : t("new_recipe")}</h1>
        ${this._field("titel", t("title"), { required: true, maxlength: 200 })}
        ${this._textarea("beschreibung", t("description"), 2)}
        <div class="pair">
          ${this._field("portionen", t("portions"), { type: "number" })}
          ${this._field("zeit_minuten", t("time"), { type: "number" })}
        </div>

        <fieldset>
          <legend>${t("ingredients")}</legend>
          ${this._fields.rows.map((row, index) => this._row(row, index))}
          <button type="button" @click=${() => this._addRow()}>${icon("plus")}${t("add_ingredient")}</button>
        </fieldset>

        ${this._textarea("schritte", t("steps"), 6, t("steps_hint"))}
        ${this._field("quelle_url", t("source_link"), { type: "url", placeholder: "https://" })}
        ${this._error ? html`<p class="alert" role="alert">${t("save_failed")}: ${this._error}</p>` : nothing}

        <div class="bar">
          <button type="button" ?disabled=${this._busy} @click=${this._cancel}>${t("cancel")}</button>
          <button class="primary" ?disabled=${this._busy}>${t("save")}</button>
        </div>
        ${
          recipe
            ? html`<button type="button" class="danger" ?disabled=${this._busy} @click=${this._askDelete}>
                ${t("delete_recipe")}
              </button>`
            : nothing
        }
      </form>
      ${this._dialog()}
    `;
  }

  _field(name, label, { type = "text", required = false, maxlength, placeholder = "" } = {}) {
    const number = type === "number";
    return html`<label>
      <span>${label}${required ? " *" : ""}</span>
      <input
        name=${name}
        type=${type}
        inputmode=${number ? "numeric" : nothing}
        min=${number ? 1 : nothing}
        maxlength=${maxlength ?? nothing}
        placeholder=${placeholder}
        enterkeyhint="next"
        autocomplete="off"
        ?required=${required}
        .value=${String(this._fields[name])}
        @input=${(event) => this._set(name, event.target.value)}
      />
    </label>`;
  }

  _textarea(name, label, rows, hint) {
    return html`<label>
      <span>${label}</span>
      ${hint ? html`<small class="muted">${hint}</small>` : nothing}
      <textarea
        name=${name}
        rows=${rows}
        .value=${this._fields[name]}
        @input=${(event) => this._set(name, event.target.value)}
      ></textarea>
    </label>`;
  }

  _row(row, index) {
    const { t } = this;
    const cell = (field, label, mode) =>
      html`<input
        class=${field}
        aria-label=${`${label} ${index + 1}`}
        placeholder=${label}
        inputmode=${mode ?? nothing}
        enterkeyhint="next"
        autocomplete="off"
        .value=${row[field]}
        @input=${(event) => {
          event.target.setCustomValidity("");
          this._setRow(index, field, event.target.value);
        }}
      />`;
    return html`<div class="row">
      ${cell("amount", t("amount"))} ${cell("unit", t("unit"))} ${cell("name", t("ingredient"))}
      <button
        type="button"
        class="round"
        aria-label=${`${t("remove_ingredient")} ${index + 1}`}
        @click=${() => this._removeRow(index)}
      >
        ${icon("close")}
      </button>
    </div>`;
  }

  _dialog() {
    if (!this._question) return nothing;
    const { title, warning, action, run } = this._question;
    const dismiss = () => (this._question = undefined);
    return html`<dialog aria-labelledby="question" @close=${dismiss}>
      <h2 id="question">${title}</h2>
      <p class="muted">${warning}</p>
      <div class="actions">
        <button @click=${dismiss}>${this.t("cancel")}</button>
        <button
          class="danger primary"
          @click=${() => {
            dismiss();
            run();
          }}
        >
          ${action}
        </button>
      </div>
    </dialog>`;
  }

  updated(changed) {
    if (changed.has("_question")) this.renderRoot.querySelector("dialog")?.showModal();
    if (changed.has("_error") && this._error) {
      this.renderRoot.querySelector(".alert").scrollIntoView({ block: "center" });
    }
  }

  _set(name, value) {
    this._fields = { ...this._fields, [name]: value };
    this._dirty = true;
  }

  _setRow(index, field, value) {
    this._set(
      "rows",
      this._fields.rows.map((row, position) => (position === index ? { ...row, [field]: value } : row))
    );
  }

  _removeRow(index) {
    const rows = this._fields.rows.filter((_, position) => position !== index);
    this._set("rows", rows.length ? rows : [emptyRow()]);
  }

  async _addRow() {
    this._fields = { ...this._fields, rows: [...this._fields.rows, emptyRow()] };
    await this.updateComplete;
    this.renderRoot.querySelector(".row:last-of-type .amount").focus();
  }

  /** Enter moves on instead of saving, because the enter key of a phone keyboard sits where "next" is expected. */
  _keydown(event) {
    if (event.key !== "Enter" || event.isComposing || event.target.localName !== "input") return;
    event.preventDefault();
    const rows = this.renderRoot.querySelectorAll(".row");
    if (event.target.className === "name" && event.target.closest(".row") === rows[rows.length - 1]) {
      this._addRow();
      return;
    }
    const inputs = [...this.renderRoot.querySelectorAll("input, textarea")];
    inputs[inputs.indexOf(event.target) + 1]?.focus();
  }

  _checkRows() {
    this.renderRoot.querySelectorAll(".row").forEach((element, index) => {
      const row = this._fields.rows[index];
      const [amount, name] = [element.querySelector(".amount"), element.querySelector(".name")];
      amount.setCustomValidity(Number.isNaN(parseAmount(row.amount)) ? this.t("amount_invalid") : "");
      name.setCustomValidity(!isEmptyRow(row) && !row.name.trim() ? this.t("ingredient_missing") : "");
    });
    return this.renderRoot.querySelector("form").reportValidity();
  }

  async _submit(event) {
    event.preventDefault();
    if (this._busy || !this._checkRows()) return;
    const fields = this._fields;
    const number = (value) => (value === "" ? null : Number(value));
    await this._run(() =>
      this.onSave({
        titel: fields.titel,
        beschreibung: fields.beschreibung.trim(),
        portionen: number(fields.portionen),
        zeit_minuten: number(fields.zeit_minuten),
        zutaten: fields.rows.filter((row) => !isEmptyRow(row)).map((row) => fromRow(row, this.language)),
        schritte: toLines(fields.schritte),
        quelle_url: fields.quelle_url.trim() || null,
      })
    );
  }

  async _run(action) {
    this._busy = true;
    this._error = undefined;
    try {
      await action();
    } catch (error) {
      this._error = error.message ?? String(error);
    } finally {
      this._busy = false;
    }
  }

  _cancel() {
    if (!this._dirty) {
      this.onClose();
      return;
    }
    const { t } = this;
    this._question = {
      title: t("discard_question"),
      warning: t("discard_warning"),
      action: t("discard"),
      run: () => this.onClose(),
    };
  }

  _askDelete() {
    const { t } = this;
    this._question = {
      title: t("delete_question", { title: this.recipe.titel }),
      warning: t("delete_warning"),
      action: t("delete"),
      run: () => this._run(() => this.onDelete()),
    };
  }

  static styles = [
    styles,
    css`
      :host {
        display: block;
        container-type: inline-size;
      }
      form {
        display: grid;
        gap: 20px;
        max-width: 720px;
        margin: 0 auto;
        padding: 16px;
      }
      label {
        display: grid;
        gap: 6px;
        align-content: start;
      }
      label > span,
      legend {
        font-weight: 600;
      }
      .pair {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 16px;
      }
      textarea {
        resize: vertical;
        field-sizing: content;
      }
      fieldset {
        display: grid;
        gap: 8px;
        margin: 0;
        padding: 0;
        border: 0;
      }
      legend {
        padding: 0 0 6px;
      }
      .row {
        display: grid;
        grid-template-columns: 1fr 1fr 44px;
        grid-template-areas: "amount unit remove" "name name name";
        gap: 8px;
        padding-bottom: 12px;
        border-bottom: 1px solid var(--divider-color);
      }
      .amount {
        grid-area: amount;
      }
      .unit {
        grid-area: unit;
      }
      .name {
        grid-area: name;
      }
      .row button {
        grid-area: remove;
      }
      fieldset > button {
        justify-self: start;
      }
      .bar {
        position: sticky;
        bottom: 0;
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 12px;
        margin: 0 -16px;
        padding: 12px 16px calc(12px + env(safe-area-inset-bottom));
        border-top: 1px solid var(--divider-color);
        background: var(--primary-background-color);
      }
      @container (min-width: 560px) {
        .row {
          grid-template-columns: 90px 130px 1fr 44px;
          grid-template-areas: "amount unit name remove";
          padding-bottom: 0;
          border: 0;
        }
        .bar {
          display: flex;
          justify-content: flex-end;
        }
      }
    `,
  ];
}

define("recipe-collection-form", RecipeForm);
