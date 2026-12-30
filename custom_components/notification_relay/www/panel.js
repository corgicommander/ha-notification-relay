/*
 * The "Notifications" page in the sidebar: a row per kind of notification, a
 * column per person or phone, a box to tick where they meet.
 */

const DOMAIN = "notification_relay";
const UNDO_MS = 8000;
const PATHS = {
  menu: "M3 6h18v2H3V6m0 5h18v2H3v-2m0 5h18v2H3v-2Z",
  plus: "M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2Z",
  pencil: "M20.7 7c.4-.4.4-1 0-1.4l-2.3-2.3a1 1 0 0 0-1.4 0l-1.8 1.8 3.7 3.7M3 17.2V21h3.8L17.8 9.9l-3.7-3.7L3 17.2Z",
  up: "M7.4 15.4 12 10.8l4.6 4.6L18 14l-6-6-6 6 1.4 1.4Z",
  down: "M7.4 8.6 12 13.2l4.6-4.6L18 10l-6 6-6-6 1.4-1.4Z",
  trash:
    "M9 3v1H4v2h1v13a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V6h1V4h-5V3H9M7 6h10v13H7V6m2 2v9h2V8H9m4 0v9h2V8h-2Z",
};
const icon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${PATHS[name]}"/></svg>`;

const STYLE = `
  :host {
    display: block; height: 100%; box-sizing: border-box;
    padding: 0 var(--safe-area-content-inset-right, var(--safe-area-inset-right, 0px))
      0 var(--safe-area-content-inset-left, var(--safe-area-inset-left, 0px));
    /* The Android app sets these itself; elsewhere they come from the browser. */
    --top: var(--safe-area-inset-top, env(safe-area-inset-top, 0px));
    --bottom: var(--safe-area-inset-bottom, env(safe-area-inset-bottom, 0px));
    background: var(--primary-background-color); color: var(--primary-text-color);
    font-family: var(--ha-font-family-body, Roboto, sans-serif); font-size: 16px; line-height: 1.4;
    --line: var(--divider-color, rgba(127, 127, 127, .3));
    --card: var(--ha-card-background, var(--card-background-color, #fff));
  }
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  svg { width: 24px; height: 24px; fill: currentColor; display: block; }
  button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; }
  button:disabled { cursor: default; opacity: .4; }
  :focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .page { display: flex; flex-direction: column; height: 100%; }
  header {
    flex: none; display: flex; align-items: center; gap: 4px;
    height: calc(var(--header-height, 56px) + var(--top));
    padding: var(--top) 12px 0;
    background: var(--app-header-background-color, var(--primary-color));
    color: var(--app-header-text-color, #fff);
    border-bottom: var(--app-header-border-bottom, none);
  }
  h1 { margin: 0; padding: 0 8px; font-size: 20px; font-weight: 400; }
  .round { width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; flex: none; }
  @media (hover: hover) {
    .round:hover:enabled, .test:hover:enabled { background: rgba(127, 127, 127, .15); }
    tbody tr:hover > * { background: color-mix(in srgb, var(--primary-text-color) 4%, var(--card)); }
  }
  main { flex: 1; min-height: 0; padding: 24px 16px calc(24px + var(--bottom)); display: flex; flex-direction: column; align-items: center; }
  .card {
    max-width: 100%; max-height: 100%; overflow: auto; background: var(--card);
    scroll-padding: 130px 0 0 340px; /* what has the focus is not left behind the fixed cells */
    border: 1px solid var(--ha-card-border-color, var(--line));
    border-radius: var(--ha-card-border-radius, 12px);
  }
  .note { max-width: 520px; padding: 32px 24px; text-align: center; color: var(--secondary-text-color); }
  table { border-collapse: separate; border-spacing: 0; }
  th, td { padding: 0; background: var(--card); font-weight: 400; text-align: left; vertical-align: middle; }
  tbody th, tbody td, tfoot th, tfoot td { border-top: 1px solid var(--line); }
  thead > tr > * { position: sticky; top: 0; z-index: 2; vertical-align: top; padding: 14px 10px 12px; }
  .kind { position: sticky; left: 0; z-index: 1; width: 340px; min-width: 340px; border-right: 1px solid var(--line); }
  thead .kind { z-index: 3; }
  .col { width: 212px; min-width: 212px; }
  .add { width: 64px; min-width: 64px; }
  thead .add { padding: 10px; }
  .add .round { color: var(--primary-color); }
  .row { display: flex; align-items: center; gap: 14px; padding: 10px 16px; min-height: 60px; width: 100%; text-align: left; }
  .row svg { width: 18px; height: 18px; flex: none; margin-left: auto; color: var(--secondary-text-color); opacity: 0; }
  .row:hover svg, .row:focus-visible svg { opacity: 1; }
  .row:focus-visible { outline-offset: -2px; }
  .none { margin: 8px 2px 0; font-size: 13px; color: var(--secondary-text-color); }
  .start { margin: 0; padding: 14px 16px; font-size: 14px; color: var(--secondary-text-color); }
  thead .start { padding: 0 6px; }
  .new { display: flex; align-items: center; gap: 14px; min-height: 52px; width: 100%; padding: 0 16px; color: var(--primary-color); font-size: 15px; font-weight: 500; }
  .row ha-icon { flex: none; color: var(--secondary-text-color); --mdc-icon-size: 24px; }
  .what { min-width: 0; }
  .label { font-weight: 500; overflow-wrap: anywhere; }
  .about { font-size: 13px; color: var(--secondary-text-color); }
  .alarm { font-size: 13px; font-weight: 500; color: var(--error-color, #db4437); }
  .name, select {
    display: block; width: 100%; font: inherit; color: inherit; border-radius: 8px;
    border: 1px solid transparent; background: transparent;
  }
  .name { height: 36px; padding: 0 8px; font-size: 18px; font-weight: 500; text-align: center; text-overflow: ellipsis; }
  .name::placeholder { color: var(--secondary-text-color); font-weight: 400; opacity: .8; }
  @media (hover: hover) { .name:hover:enabled { border-color: var(--line); } }
  .name:focus { border-color: var(--primary-color); outline: none; }
  select {
    height: 44px; margin-top: 6px; padding: 0 30px 0 12px; font-size: 16px; text-overflow: ellipsis; cursor: pointer;
    border-color: var(--line); appearance: none; -webkit-appearance: none;
    background: var(--primary-background-color)
      linear-gradient(45deg, transparent 50%, var(--secondary-text-color) 50%) no-repeat right 17px center / 6px 6px;
    background-image:
      linear-gradient(45deg, transparent 50%, var(--secondary-text-color) 50%),
      linear-gradient(-45deg, transparent 50%, var(--secondary-text-color) 50%);
    background-position: right 17px center, right 12px center;
    background-size: 5px 5px, 5px 5px; background-repeat: no-repeat;
  }
  select option, select optgroup { color: var(--primary-text-color); background: var(--card); }
  select:disabled { opacity: .6; cursor: default; }
  .empty select { color: var(--secondary-text-color); border-color: var(--primary-color); }
  .gone select { border-color: var(--error-color, #db4437); }
  .col .alarm { text-align: center; padding-top: 6px; }
  .tick { display: grid; place-items: center; min-height: 60px; cursor: pointer; }
  .tick input { width: 24px; height: 24px; margin: 0; cursor: inherit; accent-color: var(--primary-color); }
  .tick input:disabled { cursor: default; }
  .tools { display: flex; align-items: center; justify-content: center; gap: 4px; min-height: 52px; color: var(--secondary-text-color); }
  .test { height: 36px; padding: 0 12px; border-radius: 18px; font-size: 14px; font-weight: 500; white-space: nowrap; }
  .tools .round { width: 36px; height: 36px; }
  .tools svg { width: 20px; height: 20px; }
  dialog {
    width: min(480px, calc(100vw - 24px)); padding: 24px; border: 0; border-radius: 16px;
    background: var(--card); color: inherit; box-shadow: 0 8px 40px rgba(0, 0, 0, .35);
  }
  dialog::backdrop { background: rgba(0, 0, 0, .45); }
  h2 { margin: 0 0 16px; font-size: 20px; font-weight: 500; }
  .field { display: block; margin-top: 14px; font-size: 14px; color: var(--secondary-text-color); }
  .field input {
    display: block; width: 100%; height: 44px; margin-top: 4px; padding: 0 12px; font: inherit; font-size: 16px;
    color: var(--primary-text-color); background: var(--primary-background-color);
    border: 1px solid var(--line); border-radius: 8px;
  }
  .iconic { display: flex; align-items: center; gap: 12px; }
  .iconic ha-icon { color: var(--primary-text-color); margin-top: 4px; width: 24px; }
  .check { display: flex; gap: 12px; margin-top: 18px; cursor: pointer; }
  .check input { flex: none; width: 22px; height: 22px; margin: 1px 0 0; accent-color: var(--primary-color); }
  .check small, .hint { display: block; font-size: 13px; color: var(--secondary-text-color); }
  .hint { margin-top: 18px; }
  .hint code { user-select: all; padding: 2px 6px; border-radius: 4px; background: var(--primary-background-color); }
  .wrong { margin: 14px 0 0; color: var(--error-color, #db4437); font-size: 14px; }
  .actions { display: flex; align-items: center; gap: 4px; margin-top: 24px; }
  .actions .round { width: 40px; height: 40px; color: var(--secondary-text-color); }
  .actions .sure { color: var(--error-color, #db4437); }
  .space { flex: 1; }
  .text { height: 40px; padding: 0 16px; border-radius: 20px; font-weight: 500; font-size: 15px; color: var(--primary-color); }
  .save { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  @media (max-width: 700px) {
    main { padding: 12px 8px calc(12px + var(--bottom)); align-items: stretch; }
    .card { align-self: center; scroll-padding-left: 148px; }
    .about { display: none; }
    .kind { width: 148px; min-width: 134px; }
    .row { gap: 10px; padding: 8px 10px; min-height: 56px; }
    .row svg { display: none; }
    .new { padding: 0 10px; gap: 10px; }
    .row ha-icon { --mdc-icon-size: 22px; }
    .label { font-size: 15px; line-height: 1.25; }
    /* Two people fit next to each other on a phone. */
    .col { width: 152px; min-width: 111px; }
    .add { width: 54px; min-width: 54px; }
    select { padding: 0 22px 0 8px; background-position: right 12px center, right 7px center; }
    .name { font-size: 17px; padding: 0 4px; }
    .test span { display: none; }
    .test { text-transform: capitalize; }
    thead .add { padding: 10px 5px; }
    thead > tr > .col { padding: 10px 5px; }
    .test { padding: 0 8px; }
  }
`;

/** An element with properties, attributes (in `attrs`) and children. */
function el(tag, { attrs = {}, ...props } = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  node.append(...children.filter(Boolean));
  return node;
}

class NotificationRelayPanel extends HTMLElement {
  constructor() {
    super();
    // Boxes just ticked, until Home Assistant has confirmed them: "<column>/<category>" -> on.
    this._pending = new Map();
    this.attachShadow({ mode: "open" }).innerHTML = `
      <style>${STYLE}</style>
      <div class="page">
        <header>
          <button class="round" id="menu" aria-label="Menu" hidden>${icon("menu")}</button>
          <h1>Notifications</h1>
        </header>
        <main><div class="card" id="card"><p class="note" role="status">Loading…</p></div></main>
      </div>
      <dialog aria-labelledby="title"></dialog>`;
    this._dialog = this.shadowRoot.querySelector("dialog");
    this._card = this.shadowRoot.getElementById("card");
    this._menu = this.shadowRoot.getElementById("menu");
    this._menu.addEventListener("click", () => this._fire("hass-toggle-menu"));
  }

  connectedCallback() {
    this._here = true;
    this._subscribe();
  }

  disconnectedCallback() {
    this._here = false;
    clearTimeout(this._again);
    this._unsubscribe?.then((stop) => stop?.()).catch(() => {});
    this._unsubscribe = undefined;
  }

  set hass(hass) {
    this._hass = hass;
    this._showMenu();
    this._subscribe();
  }

  set narrow(narrow) {
    this._narrow = narrow;
    this._showMenu();
  }

  _showMenu() {
    this._menu.hidden = !this._narrow && this._hass?.dockedSidebar !== "always_hidden";
  }

  _fire(type, detail) {
    this.dispatchEvent(new CustomEvent(type, { detail, bubbles: true, composed: true }));
  }

  // ------------------------------------------------------------------- data

  _subscribe() {
    if (this._unsubscribe || !this._here || !this._hass) return;
    this._unsubscribe = this._hass.connection.subscribeMessage((state) => this._show(state), {
      type: `${DOMAIN}/subscribe`,
    });
    this._unsubscribe.catch(() => {
      // Home Assistant is starting, or the integration is off.
      this._state = undefined;
      this._shape = undefined;
      this._card.replaceChildren(
        el("p", { className: "note", textContent: "Notification Relay isn't running. Trying again…" }),
      );
      this._again = setTimeout(() => {
        this._unsubscribe = undefined;
        this._subscribe();
      }, 5000);
    });
  }

  /** Send a change; returns the answer, or false when it failed, and says why. */
  async _change(command, data) {
    try {
      return (await this._hass.callWS({ type: `${DOMAIN}/${command}`, ...data })) ?? true;
    } catch (err) {
      this._toast(err?.message || "That didn't work. Try again.");
      return false;
    }
  }

  _toast(message, action) {
    this._fire("hass-notification", { message, action, duration: action ? UNDO_MS : 4000 });
  }

  async _tick(column, category, input) {
    const key = `${column.id}/${category.id}`;
    const wanted = input.checked;
    this._pending.set(key, wanted);
    this._update();
    await this._change("column/update", { column_id: column.id, categories: { [category.id]: wanted } });
    // Unless it was ticked again meanwhile.
    if (this._pending.get(key) === wanted) this._pending.delete(key);
    this._update();
  }

  async _choosePhone(column, select) {
    await this._change("column/update", { column_id: column.id, device_id: select.value || null });
    this._update();
  }

  async _rename(column, input) {
    await this._change("column/update", { column_id: column.id, name: input.value });
    this._update();
  }

  async _add() {
    const added = await this._change("column/add", {});
    if (!added) return;
    this._focusOn = added.column_id;
    this._focusNew();
  }

  /** Start typing the name of a column that was just added. */
  _focusNew() {
    const input = this._focusOn && this.shadowRoot.querySelector(`[data-key="name/${this._focusOn}"]`);
    if (!input) return;
    this._focusOn = undefined;
    input.focus();
    input.scrollIntoView({ block: "nearest", inline: "center" });
  }

  async _remove(column) {
    const now = this._state.columns.find(({ id }) => id === column.id) || column;
    const position = this._state.columns.indexOf(now);
    // The next column slides under the finger: a double tap must not take that one too.
    if (this._removing) return;
    this._removing = true;
    const removed = await this._change("column/remove", { column_id: column.id });
    setTimeout(() => (this._removing = false), 700);
    if (!removed) return;
    const { columns } = this._state;
    const next = columns[Math.min(Math.max(position, 0), columns.length - 1)];
    this._focus(next ? `remove/${next.id}` : "add");
    this._toast(`${now.name || "Column"} removed`, {
      text: "Undo",
      action: () =>
        this._change("column/add", {
          name: now.name,
          // A phone that is gone can't be chosen again.
          device_id: now.missing ? null : now.device_id,
          categories: now.categories,
          position: Math.max(position, 0),
        }),
    });
  }

  _focus(key) {
    this.shadowRoot.querySelector(`[data-key="${key}"]`)?.focus({ preventScroll: true });
  }

  async _test(column, button) {
    if (this._removing) return;
    button.disabled = true;
    const sent = await this._change("column/test", { column_id: column.id });
    if (sent) this._toast(`Test sent to ${this._column(column.id)?.phone_name || "the phone"}`);
    this._update();
  }

  _column(id) {
    return this._state?.columns.find((column) => column.id === id);
  }

  // ---------------------------------------------------------------- showing

  _show(state) {
    this._state = state;
    const { categories, columns, phones, can_edit: canEdit } = state;
    // Built anew only when rows, columns or phones change, so that a menu stays open
    // and the cursor stays where it is when a box is ticked elsewhere.
    const shape = JSON.stringify([
      categories,
      columns.map(({ id, device_id, missing, phone_name }) => [id, missing && [device_id, phone_name]]),
      phones,
      canEdit,
    ]);
    if (shape !== this._shape) {
      this._shape = shape;
      this._build();
    }
    this._update();
    this._focusNew();
  }

  _build() {
    const active = this.shadowRoot.activeElement;
    const typing = active?.classList.contains("name") ? active.value : null;
    const key = active?.dataset?.key;
    const { scrollLeft, scrollTop } = this._card;
    const { categories, columns } = this._state;
    const table = el(
      "table",
      {},
      el("thead", {}, el("tr", {},
        el("th", { className: "kind", scope: "col" }, columns.length
          ? el("span", { className: "sr", textContent: "Notification" })
          : el("p", { className: "start", textContent: "Add a column for each person or phone." })),
        ...columns.map((column) => this._head(column)),
        this._state.can_edit && this._plus(columns.length),
      )),
      el("tbody", {},
        ...categories.map((category) => this._row(category)),
        !categories.length && el("tr", {},
          el("th", { className: "kind", scope: "row" }, el("p", { className: "start", textContent: "Add a row for each kind of notification, such as Laundry." })),
          el("td", { colSpan: columns.length + 1 }))),
      this._state.can_edit && el("tfoot", {}, el("tr", {},
        el("td", { className: "kind" }, this._newCategory()),
        ...columns.map((column) => this._tools(column)),
        el("td", { className: "add" }),
      )),
    );
    this._card.replaceChildren(table);
    this._card.scrollLeft = scrollLeft;
    this._card.scrollTop = scrollTop;
    const again = key && this.shadowRoot.querySelector(`[data-key="${key}"]`);
    if (!again) return;
    if (typing !== null) again.value = typing;
    again.focus({ preventScroll: true });
  }

  _head(column) {
    const canEdit = this._state.can_edit;
    const name = el("input", {
      className: "name", type: "text", maxLength: 60, placeholder: "Name", autocomplete: "off", disabled: !canEdit,
      attrs: { "aria-label": "Name of this column", "data-key": `name/${column.id}`, enterkeyhint: "done" },
    });
    name.addEventListener("keydown", (event) => {
      if (event.key === "Escape") name.value = this._typing?.before ?? "";
      if (event.key === "Enter" || event.key === "Escape") name.blur();
    });
    name.addEventListener("focus", () => {
      // After a rebuild the same typing goes on.
      if (this._typing?.id !== column.id) this._typing = { id: column.id, before: name.value };
    });
    name.addEventListener("blur", () => {
      if (!name.isConnected) return;
      const before = this._typing?.before;
      this._typing = undefined;
      // Untouched: somebody else may have renamed it meanwhile.
      if (name.value.trim() !== before) this._rename(column, name);
      else this._update();
    });
    const select = el("select", {
      disabled: !canEdit, attrs: { "aria-label": "Phone", "data-key": `phone/${column.id}` },
    });
    select.append(el("option", { value: "", textContent: "Choose a phone" }));
    if (column.missing) {
      select.append(el("option", { value: column.device_id, textContent: column.phone_name || "Unknown phone", disabled: true }));
    }
    const option = (phone) => el("option", { value: phone.device_id, textContent: phone.name });
    const { phones } = this._state;
    select.append(...phones.filter((phone) => phone.is_phone).map(option));
    const others = phones.filter((phone) => !phone.is_phone);
    if (others.length) select.append(el("optgroup", { label: "Not a phone" }, ...others.map(option)));
    select.addEventListener("change", () => this._choosePhone(column, select));
    const alarm = el("div", { className: "alarm", textContent: "No longer connected", hidden: !column.missing });
    const none = !phones.length && !column.missing && el("p", { className: "none", textContent: "No phones yet. Install the Home Assistant app on a phone, sign in and allow notifications." });
    const head = el("th", { className: "col", scope: "col" }, name, select, alarm, none);
    head.dataset.column = column.id;
    return head;
  }

  _plus(count) {
    const label = "Add a person or phone";
    const button = el("button", { className: "round", type: "button", title: label, innerHTML: icon("plus"), attrs: { "aria-label": label, "data-key": "add" } });
    button.addEventListener("click", async () => {
      button.disabled = true;
      await this._add();
      button.disabled = false;
    });
    return el("th", { className: "add" }, button, count === 0 && el("span", { className: "sr", textContent: label }));
  }

  _row(category) {
    const words = el("div", { className: "what" },
      el("div", { className: "label", textContent: category.name }),
      category.description && el("div", { className: "about", textContent: category.description }),
      category.critical && el("div", { className: "alarm", textContent: "Nobody gets this", hidden: true, attrs: { "data-nobody": category.id } }),
    );
    const cells = this._state.columns.map((column) => {
      const input = el("input", {
        type: "checkbox", disabled: !this._state.can_edit,
        attrs: { "data-key": `tick/${column.id}/${category.id}`, "data-column": column.id, "data-category": category.id },
      });
      input.addEventListener("change", () => this._tick(column, category, input));
      return el("td", { className: "col" }, el("label", { className: "tick" }, input));
    });
    const label = this._state.can_edit
      ? el("button", { className: "row", type: "button", title: "Change this category", innerHTML: icon("pencil"), attrs: { "data-key": `category/${category.id}` } })
      : el("div", { className: "row" });
    label.prepend(el("ha-icon", { attrs: { icon: category.icon } }), words);
    label.addEventListener("click", () => this._state.can_edit && this._edit(category.id));
    return el("tr", {},
      el("th", { className: "kind", scope: "row" }, label),
      ...cells,
      this._state.can_edit && el("td", { className: "add" }),
    );
  }

  _tools(column) {
    const test = el("button", { className: "test", type: "button", title: "Send a test notification", attrs: { "data-key": `test/${column.id}`, "aria-label": "Send a test notification" } }, el("span", { textContent: "Send " }), "test");
    test.addEventListener("click", () => this._test(column, test));
    const remove = el("button", { className: "round", type: "button", title: "Remove this column", innerHTML: icon("trash"), attrs: { "data-key": `remove/${column.id}` } });
    remove.addEventListener("click", () => this._remove(column));
    return el("td", { className: "col" }, el("div", { className: "tools" }, test, remove));
  }

  // ------------------------------------------------------------- categories

  _newCategory() {
    const button = el("button", { className: "new", type: "button", innerHTML: icon("plus"), attrs: { "data-key": "new" } }, "Category");
    button.setAttribute("aria-label", "Add a category");
    button.addEventListener("click", () => this._edit());
    return button;
  }

  /** The dialog to change a category, or to add one. */
  _edit(id) {
    const { categories } = this._state;
    const category = categories.find((one) => one.id === id) || { name: "", icon: "", description: "" };
    const name = el("input", { type: "text", required: true, maxLength: 60, value: category.name, placeholder: "Laundry", autocomplete: "off" });
    const about = el("input", { type: "text", maxLength: 200, value: category.description, placeholder: "The washer or dryer is done", autocomplete: "off" });
    const sign = el("input", { type: "text", value: category.icon, placeholder: "mdi:washing-machine", autocomplete: "off", autocapitalize: "off", spellcheck: false });
    const preview = el("ha-icon", { attrs: { icon: category.icon || "mdi:bell-outline" } });
    sign.addEventListener("input", () => preview.setAttribute("icon", sign.value.trim() || "mdi:bell-outline"));
    const box = (checked, title, explanation) => {
      const input = el("input", { type: "checkbox", checked });
      return { input, label: el("label", { className: "check" }, input, el("span", {}, title, el("small", { textContent: explanation }))) };
    };
    const critical = box(Boolean(category.critical), "Safety alert", "On for every new column, and sent to all phones if the chosen ones are gone.");
    const wrong = el("p", { className: "wrong", hidden: true, attrs: { role: "alert" } });

    const run = async (command, data) => {
      try {
        await this._hass.callWS({ type: `${DOMAIN}/category/${command}`, ...data });
        return true;
      } catch (err) {
        wrong.textContent = err?.message || "That didn't work. Try again.";
        wrong.hidden = false;
        return false;
      }
    };
    const close = () => this._dialog.close();
    const move = (step, label, glyph) => {
      const button = el("button", { className: "round", type: "button", title: label, innerHTML: icon(glyph), attrs: { "aria-label": label } });
      const at = () => this._state.categories.findIndex((one) => one.id === id);
      const show = () => (button.disabled = !this._state.categories[at() + step]);
      button.addEventListener("click", async () => {
        button.disabled = true;
        await run("update", { category_id: id, position: at() + step });
        moves.forEach((one) => one.show());
      });
      return { button, show };
    };
    const moves = id ? [move(-1, "Move up", "up"), move(1, "Move down", "down")] : [];
    moves.forEach((one) => one.show());
    const remove = id && el("button", { className: "round", type: "button", title: "Remove", innerHTML: icon("trash"), attrs: { "aria-label": "Remove this category" } });
    const asking = el("span", { className: "sr", attrs: { role: "status" } });
    let asked = 0;
    remove?.addEventListener("click", async () => {
      if (!asked) {
        asked = Date.now();
        remove.className = "text sure";
        remove.textContent = "Remove?";
        remove.setAttribute("aria-label", asking.textContent = "Press again to remove this category");
      } else if (Date.now() - asked < 700) {
        // The second half of a double tap is no answer.
      } else if (await run("remove", { category_id: id })) close();
    });
    const cancel = el("button", { className: "text", type: "button", textContent: "Cancel" });
    cancel.addEventListener("click", close);
    const save = el("button", { className: "text save", type: "submit", textContent: id ? "Save" : "Add" });
    const form = el("form", {},
      el("h2", { id: "title", textContent: id ? "Category" : "New category" }),
      el("label", { className: "field" }, "Name", name),
      el("label", { className: "field" }, "What it covers", about),
      el("label", { className: "field" }, "Icon", el("span", { className: "iconic" }, sign, preview)),
      critical.label,
      id && el("p", { className: "hint" }, "In automations: ", el("code", { textContent: id })),
      wrong,
      asking,
      el("div", { className: "actions" }, remove, ...moves.map((one) => one.button), el("span", { className: "space" }), cancel, save),
    );
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      save.disabled = true;
      const data = {
        name: name.value,
        description: about.value.trim(),
        icon: sign.value.trim() || "mdi:bell-outline",
        critical: critical.input.checked,
      };
      // Only what was changed here, so that somebody else's change stays.
      const changed = Object.fromEntries(Object.entries(data).filter(([key, value]) => value !== category[key]));
      if (await run(id ? "update" : "add", id ? { category_id: id, ...changed } : data)) close();
      save.disabled = false;
    });
    this._dialog.onclose = () => this._focus(categories.some((one) => one.id === id) ? `category/${id}` : "new");
    this._dialog.replaceChildren(form);
    this._dialog.showModal();
    if (!id) name.focus();
  }

  /** Put the current values into the table. */
  _update() {
    if (!this._state) return;
    const root = this.shadowRoot;
    const at = (key) => root.querySelector(`[data-key="${key}"]`);
    const isOn = (column, id) => this._pending.get(`${column.id}/${id}`) ?? column.categories.includes(id);
    const { columns, categories } = this._state;
    for (const column of columns) {
      const who = column.name || "this column";
      const name = at(`name/${column.id}`);
      if (name && name !== root.activeElement) name.value = column.name;
      const select = at(`phone/${column.id}`);
      if (select) {
        select.value = column.device_id || "";
        select.setAttribute("aria-label", `Phone for ${who}`);
        const head = select.closest("th");
        head.classList.toggle("empty", !column.device_id);
        head.classList.toggle("gone", column.missing);
      }
      const test = at(`test/${column.id}`);
      if (test) test.disabled = !column.device_id || column.missing;
      at(`remove/${column.id}`)?.setAttribute("aria-label", `Remove ${who}`);
      for (const category of categories) {
        const input = at(`tick/${column.id}/${category.id}`);
        if (!input) continue;
        input.checked = isOn(column, category.id);
        input.setAttribute("aria-label", `${category.name} for ${who}`);
      }
    }
    root.querySelectorAll("[data-nobody]").forEach((note) => {
      note.hidden = columns.some(
        (column) => column.device_id && !column.missing && isOn(column, note.dataset.nobody),
      );
    });
  }
}

if (!customElements.get("notification-relay-panel")) {
  customElements.define("notification-relay-panel", NotificationRelayPanel);
}
