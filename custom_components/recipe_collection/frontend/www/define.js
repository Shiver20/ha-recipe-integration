/**
 * Register a component unless the browser tab already has it.
 *
 * After an update, Home Assistant loads the new files into tabs that are still open, and a name cannot be registered
 * twice. Such a tab keeps the version it has until the user reloads it.
 */
export const define = (name, component) => {
  if (!customElements.get(name)) customElements.define(name, component);
};
