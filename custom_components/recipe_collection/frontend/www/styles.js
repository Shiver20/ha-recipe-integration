import { css } from "./vendor/lit-core.min.js";

/** Buttons, fields and dialogs, in the colors of the active Home Assistant theme. */
export const styles = css`
  :host {
    color: var(--primary-text-color);
    font-family: var(--ha-font-family-body, Roboto, Noto, sans-serif);
    font-size: 16px;
    line-height: 1.5;
  }
  *,
  *::before,
  *::after {
    box-sizing: border-box;
    min-width: 0;
  }
  h1,
  h2,
  p,
  ul,
  ol {
    margin: 0;
    padding: 0;
  }
  h1 {
    font-size: 24px;
    font-weight: 600;
    line-height: 1.25;
    overflow-wrap: anywhere;
  }
  h2 {
    font-size: 17px;
    font-weight: 600;
  }
  a {
    color: inherit;
  }
  .icon {
    width: 24px;
    height: 24px;
    fill: currentColor;
    flex: none;
  }
  .muted {
    color: var(--secondary-text-color);
  }
  button,
  .button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    min-height: 44px;
    padding: 0 18px;
    border: 1px solid var(--divider-color);
    border-radius: 10px;
    background: transparent;
    color: inherit;
    font: inherit;
    font-weight: 600;
    text-decoration: none;
    cursor: pointer;
  }
  .primary {
    border-color: transparent;
    background: var(--primary-text-color);
    color: var(--card-background-color, var(--primary-background-color));
  }
  .danger {
    color: var(--error-color);
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .chip {
    flex: none;
    max-width: 100%;
    padding: 0 16px;
    border-radius: 22px;
    font-weight: 500;
    overflow-wrap: anywhere;
  }
  .danger.primary {
    background: var(--error-color);
    color: #fff;
  }
  .round {
    width: 44px;
    padding: 0;
    border-color: transparent;
    border-radius: 50%;
    flex: none;
  }
  button:disabled {
    opacity: 0.5;
    cursor: default;
  }
  @media (hover: hover) {
    button:not(:disabled):hover,
    .button:hover {
      filter: brightness(0.92);
    }
    .round:hover {
      background: var(--divider-color);
    }
  }
  :is(button, a, input, textarea):focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: 2px;
  }
  input,
  textarea {
    width: 100%;
    min-height: 44px;
    padding: 9px 12px;
    border: 1px solid var(--divider-color);
    border-radius: 10px;
    background: var(--card-background-color);
    color: inherit;
    font: inherit;
  }
  ::placeholder {
    color: var(--secondary-text-color);
    opacity: 1;
  }
  .alert {
    padding: 12px 14px;
    border: 1px solid var(--error-color);
    border-radius: 10px;
  }
  dialog {
    width: min(400px, calc(100vw - 32px));
    padding: 20px;
    border: 1px solid var(--divider-color);
    border-radius: 16px;
    background: var(--card-background-color);
    color: inherit;
  }
  dialog::backdrop {
    background: rgb(0 0 0 / 0.55);
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 8px;
    margin-top: 20px;
  }
`;
