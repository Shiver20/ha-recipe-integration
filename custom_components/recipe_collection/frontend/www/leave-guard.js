/**
 * Ask before a link, such as one in the sidebar, or closing the tab throws away unsaved changes.
 *
 * `ask(leave)` puts the question, and `leave()` follows the link. Returns a function that ends the guard. The back
 * button is not covered: Home Assistant always hears of it first, so the page itself holds on to the form.
 */
export const guardLinks = (isDirty, ask) => {
  const onClick = (event) => {
    if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || !isDirty()) return;
    const link = event.composedPath().find((element) => element.localName === "a" && element.href);
    if (!link || (link.target && link.target !== "_self") || new URL(link.href).origin !== location.origin) return;
    const { href } = link;
    event.preventDefault();
    event.stopImmediatePropagation();
    ask(() => {
      history.pushState(null, "", href);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    });
  };
  const onUnload = (event) => {
    if (isDirty()) event.preventDefault();
  };

  window.addEventListener("click", onClick, true);
  window.addEventListener("beforeunload", onUnload);
  return () => {
    window.removeEventListener("click", onClick, true);
    window.removeEventListener("beforeunload", onUnload);
  };
};
