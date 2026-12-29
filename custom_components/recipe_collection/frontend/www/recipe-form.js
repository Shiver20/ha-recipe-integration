import { addCategory, allCategories, hasCategory, toggleCategory } from "./categories.js";
import { define } from "./define.js";
import { icon } from "./icons.js";
import { emptyRow, fromRow, isEmptyRow, parseAmount, toRow } from "./ingredients.js";
import { guardLinks } from "./leave-guard.js";
import { toJpeg } from "./photo.js";
import { linkIn, toLines } from "./recipes.js";
import { styles } from "./styles.js";
import { LitElement, css, html, nothing } from "./vendor/lit-core.min.js";

const blank = () => ({
  titel: "",
  beschreibung: "",
  portionen: "",
  zeit_minuten: "",
  schritte: "",
  quelle_url: "",
  tags: [],
  own_category: "",
  rows: [emptyRow()],
});

const fieldsOf = (recipe, language) => ({
  titel: recipe.titel,
  beschreibung: recipe.beschreibung,
  portionen: recipe.portionen ?? "",
  zeit_minuten: recipe.zeit_minuten ?? "",
  schritte: recipe.schritte.join("\n"),
  quelle_url: recipe.quelle_url ?? "",
  tags: recipe.tags ?? [],
  own_category: "",
  rows: [...recipe.zutaten.map((ingredient) => toRow(ingredient, language)), emptyRow()],
});

// An import leaves these alone, so it does not have to ask before it replaces the rest.
const KEPT_ON_IMPORT = ["quelle_url", "tags", "own_category"];

/**
 * The form to add or edit a recipe.
 *
 * `onImport(url)` resolves to `{ recipe, photo, imageFailed }`, which replaces what is in the form. Calls `onSave(id, fields)`, which resolves to the stored recipe, then `onSavePhoto(id, photo)` if the photo changed,
 * with null to remove it, and `onDone(id)`. It shows their rejections and those of `onDelete()`. `onClose()` is for
 * leaving without saving.
 */
class RecipeForm extends LitElement {
  static properties = {
    recipe: { attribute: false },
    t: { attribute: false },
    language: { attribute: false },
    categories: { attribute: false },
    onImport: { attribute: false },
    onSave: { attribute: false },
    onSavePhoto: { attribute: false },
    onDone: { attribute: false },
    onDelete: { attribute: false },
    onClose: { attribute: false },
    _fields: { state: true },
    _busy: { state: true },
    _error: { state: true },
    _question: { state: true },
    _photo: { state: true },
    _photoError: { state: true },
    _importing: { state: true },
    _importError: { state: true },
    _imported: { state: true },
  };

  constructor() {
    super();
    this._fields = blank();
    this._dirty = false;
    this._edited = false;
    this._busy = false;
    this._importing = false;
  }

  willUpdate(changed) {
    if (changed.has("recipe") && this.recipe?.id !== changed.get("recipe")?.id) {
      this._fields = this.recipe ? fieldsOf(this.recipe, this.language) : blank();
      this._savedId = this.recipe?.id;
      this._setPhoto(undefined);
      this._dirty = false;
      this._edited = false;
      this._imported = undefined;
      this._importError = undefined;
    }
  }

  connectedCallback() {
    super.connectedCallback();
    this._endGuard = guardLinks(
      () => this._dirty,
      (leave) => this.askToLeave(leave)
    );
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    this._endGuard();
    URL.revokeObjectURL(this._preview);
  }

  render() {
    const { t, recipe } = this;
    const imported = this._imported;
    return html`
      <form @submit=${this._submit} @keydown=${this._keydown}>
        <h1>${t(recipe ? "edit" : "new_recipe")}</h1>
        ${
          imported
            ? html`<p class="notice" role="status">
                ${t("import_done")} ${imported.imageFailed ? t("import_no_photo") : nothing}
              </p>`
            : nothing
        }
        ${this._photoField()} ${this._field("titel", t("title"), { required: true, maxlength: 200 })}
        ${this._textarea("beschreibung", t("description"), 2)}
        <div class="pair">
          ${this._field("portionen", t("portions"), { type: "number" })}
          ${this._field("zeit_minuten", t("time"), { type: "number" })}
        </div>
        ${this._categoryField()}

        <fieldset>
          <legend>${t("ingredients")}</legend>
          ${this._fields.rows.map((row, index) => this._row(row, index))}
          <button type="button" @click=${() => this._addRow()}>${icon("plus")}${t("add_ingredient")}</button>
        </fieldset>

        ${this._textarea("schritte", t("steps"), 6, t("steps_hint"))}
        ${this._linkField()}
        ${this._error ? html`<p class="alert error" role="alert">${this._error}</p>` : nothing}

        <div class="bar">
          <button type="button" ?disabled=${this._busy} @click=${this._cancel}>${t("cancel")}</button>
          <button class="primary" ?disabled=${this._busy || this._importing}>${t("save")}</button>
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

  _categoryField() {
    const { t } = this;
    const { tags, own_category } = this._fields;
    return html`<fieldset>
      <legend>${t("categories")}</legend>
      <div class="chips">
        ${allCategories(this.categories, tags, this.language).map((name) => {
          const chosen = hasCategory(tags, name);
          return html`<button
            type="button"
            class="chip ${chosen ? "primary" : ""}"
            aria-pressed=${chosen}
            @click=${() => this._set("tags", toggleCategory(tags, name))}
          >
            ${name}
          </button>`;
        })}
      </div>
      <div class="own-category">
        <input
          name="own_category"
          aria-label=${t("own_category")}
          placeholder=${t("own_category")}
          maxlength="40"
          enterkeyhint="done"
          autocomplete="off"
          .value=${own_category}
          @input=${(event) => this._set("own_category", event.target.value)}
        />
        <button
          type="button"
          aria-label=${t("add_category")}
          ?disabled=${!own_category.trim()}
          @click=${this._addCategory}
        >
          ${icon("plus")}
        </button>
      </div>
    </fieldset>`;
  }

  /** Return the chosen categories with the one still in the text field, which people forget to add. */
  _chosenCategories() {
    return addCategory(this._fields.tags, this._fields.own_category, this.categories);
  }

  _addCategory() {
    this._set("tags", this._chosenCategories());
    this._set("own_category", "");
    this.renderRoot.querySelector("[name=own_category]").focus();
  }

  _linkField() {
    const { t } = this;
    return html`<div class="link">
      ${this._field("quelle_url", t("source_link"), { type: "url", placeholder: "https://", hint: t("import_hint") })}
      <button
        type="button"
        aria-label=${t("import_label")}
        ?disabled=${this._busy || this._importing || !this._fields.quelle_url.trim()}
        @click=${this._import}
      >
        ${t(this._importing ? "import_running" : "import_start")}
      </button>
      ${this._importError ? html`<p class="alert" role="alert">${this._importError}</p>` : nothing}
    </div>`;
  }

  async _import() {
    const { t } = this;
    const url = linkIn(this._fields.quelle_url);
    this._importError = url ? undefined : t("import_invalid_url");
    if (!url) return;
    this._importing = true;
    try {
      const imported = await this.onImport(url);
      if (!this.isConnected) return;
      if (!this.recipe && !this._edited) {
        this._fill(imported);
        return;
      }
      this._question = {
        title: t("import_question"),
        warning: t("import_warning"),
        action: t("import_replace"),
        run: () => this._fill(imported),
      };
    } catch (error) {
      const key = error.translation_key ?? "";
      this._importError = key.startsWith("import_") ? t(key) : `${t("import_failed")}: ${error.message ?? error}`;
    } finally {
      this._importing = false;
    }
  }

  _fill(imported) {
    const kept = { tags: this._fields.tags, own_category: this._fields.own_category };
    this._fields = { ...fieldsOf(imported.recipe, this.language), ...kept };
    this._setPhoto(imported.photo);
    this._edited = false;
    this._imported = imported;
  }

  _photoField() {
    const { t } = this;
    const current = this._photo === undefined ? this.recipe?.bild_urls?.full : this._preview;
    return html`<div class="photo" role="group" aria-label=${t("photo")}>
      ${current ? html`<img src=${current} alt=${t("photo")} />` : nothing}
      <div>
        <button type="button" ?disabled=${this._busy} @click=${this._choosePhoto}>
          ${icon("camera")}${t(current ? "replace_photo" : "choose_photo")}
        </button>
        ${
          current
            ? html`<button type="button" ?disabled=${this._busy} @click=${() => this._setPhoto(null)}>
                ${icon("close")}${t("remove_photo")}
              </button>`
            : nothing
        }
      </div>
      <input type="file" accept="image/*" hidden aria-label=${t("photo")} @change=${this._photoChosen} />
      ${this._photoError ? html`<p class="alert" role="alert">${this._photoError}</p>` : nothing}
    </div>`;
  }

  _choosePhoto() {
    this.renderRoot.querySelector("input[type=file]").click();
  }

  async _photoChosen(event) {
    const [file] = event.target.files;
    event.target.value = "";
    if (!file) return;
    this._busy = true;
    try {
      this._setPhoto(await toJpeg(file));
    } catch {
      this._photoError = this.t("photo_unreadable");
    } finally {
      this._busy = false;
    }
  }

  /** `undefined` leaves the stored photo alone, null removes it. */
  _setPhoto(photo) {
    URL.revokeObjectURL(this._preview);
    this._preview = photo ? URL.createObjectURL(photo) : undefined;
    this._photo = photo;
    this._photoError = undefined;
    this._dirty = true;
    this._edited = true;
  }

  _field(name, label, { type = "text", required = false, maxlength, placeholder = "", hint } = {}) {
    const number = type === "number";
    return html`<label>
      <span>${label}${required ? " *" : ""}</span>
      ${hint ? html`<small class="muted">${hint}</small>` : nothing}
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
        @input=${(event) => this._setRow(index, field, event.target.value)}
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
    if (changed.has("_question")) this.renderRoot.querySelector("dialog:not([open])")?.showModal();
    if (changed.has("_error") && this._error) {
      this.renderRoot.querySelector(".error").scrollIntoView({ block: "center" });
    }
    if (changed.has("_importError") && this._importError) {
      this.renderRoot.querySelector(".link .alert").scrollIntoView({ block: "center" });
    }
    if (changed.has("_imported") && this._imported) {
      this.renderRoot.querySelector("h1").scrollIntoView({ block: "center" });
    }
  }

  _set(name, value) {
    this._fields = { ...this._fields, [name]: value };
    this._dirty = true;
    if (!KEPT_ON_IMPORT.includes(name)) this._edited = true;
  }

  /** Any change can settle a complaint about another field, and the browser submits no form that has one. */
  _setRows(rows) {
    for (const input of this.renderRoot.querySelectorAll(".row input")) input.setCustomValidity("");
    this._set("rows", rows);
  }

  _setRow(index, field, value) {
    this._setRows(this._fields.rows.map((row, position) => (position === index ? { ...row, [field]: value } : row)));
  }

  _removeRow(index) {
    const rows = this._fields.rows.filter((_, position) => position !== index);
    this._setRows(rows.length ? rows : [emptyRow()]);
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
    if (event.target.name === "own_category" && event.target.value.trim()) {
      this._addCategory();
      return;
    }
    const rows = this.renderRoot.querySelectorAll(".row");
    if (event.target.className === "name" && event.target.closest(".row") === rows[rows.length - 1]) {
      this._addRow();
      return;
    }
    const inputs = [...this.renderRoot.querySelectorAll("input:not([hidden]), textarea")];
    inputs[inputs.indexOf(event.target) + 1]?.focus();
  }

  _checkRows() {
    this.renderRoot.querySelectorAll(".row").forEach((element, index) => {
      const row = this._fields.rows[index];
      const [amount, name] = [element.querySelector(".amount"), element.querySelector(".name")];
      amount.setCustomValidity(Number.isNaN(parseAmount(row.amount, row.unit)) ? this.t("amount_invalid") : "");
      name.setCustomValidity(!isEmptyRow(row) && !row.name.trim() ? this.t("ingredient_missing") : "");
    });
    return this.renderRoot.querySelector("form").reportValidity();
  }

  async _submit(event) {
    event.preventDefault();
    if (this._busy || !this._checkRows()) return;
    const fields = this._fields;
    const number = (value) => (value === "" ? null : Number(value));
    await this._run(async () => {
      const saved = await this.onSave(this._savedId, {
        titel: fields.titel,
        beschreibung: fields.beschreibung.trim(),
        portionen: number(fields.portionen),
        zeit_minuten: number(fields.zeit_minuten),
        zutaten: fields.rows.filter((row) => !isEmptyRow(row)).map((row) => fromRow(row, this.language)),
        schritte: toLines(fields.schritte),
        quelle_url: fields.quelle_url.trim() || null,
        tags: this._chosenCategories(),
      });
      // Remembered, so that another try after a failed photo does not create the recipe twice.
      this._savedId = saved.id;
      if (this._photo !== undefined) await this._run(() => this.onSavePhoto(saved.id, this._photo), "photo_failed");
      if (!this._error && this.isConnected) this.onDone(saved.id);
    });
  }

  async _run(action, failure = "save_failed") {
    this._busy = true;
    this._error = undefined;
    try {
      await action();
    } catch (error) {
      this._error = `${this.t(failure)}: ${error.message ?? error}`;
    } finally {
      this._busy = false;
    }
  }

  _cancel() {
    if (!this._dirty) {
      this.onClose();
      return;
    }
    this.askToLeave(() => this.onClose());
  }

  get unsaved() {
    return this._dirty;
  }

  askToLeave(leave) {
    const { t } = this;
    this._question = {
      title: t("discard_question"),
      warning: t("discard_warning"),
      action: t("discard"),
      run: () => {
        this._dirty = false;
        leave();
      },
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
      input,
      textarea {
        scroll-margin-block: 90px;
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
      .own-category {
        display: grid;
        grid-template-columns: 1fr auto;
        gap: 8px;
      }
      .photo {
        display: grid;
        gap: 12px;
      }
      .photo img {
        width: 100%;
        height: 200px;
        border-radius: 14px;
        object-fit: cover;
      }
      .photo div {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
      }
      .link {
        display: grid;
        grid-template-columns: 1fr auto;
        align-items: end;
        gap: 8px;
      }
      .link .alert {
        grid-column: 1 / -1;
      }
      .notice {
        padding: 12px 14px;
        border: 1px solid var(--primary-color);
        border-radius: 10px;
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
