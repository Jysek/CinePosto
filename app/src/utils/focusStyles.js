// Stili che il browser non eredita dal design system: focus da tastiera,
// selezione del testo e scrollbar. Si installano una volta sul web e si
// rimuovono allo smontaggio dell'app.
const FOCUS_CSS = `
  :focus-visible {
    outline: 2px solid #FFFFFF !important;
    outline-offset: 2px !important;
  }
  a:focus-visible,
  button:focus-visible,
  input:focus-visible,
  textarea:focus-visible,
  select:focus-visible,
  [role="button"]:focus-visible,
  [role="link"]:focus-visible,
  [role="tab"]:focus-visible,
  [tabindex]:focus-visible {
    outline: 2px solid #FFFFFF !important;
    outline-offset: 2px !important;
    border-radius: 4px;
  }
  ::selection {
    background: #E50914;
    color: #FFFFFF;
  }
  * {
    scrollbar-color: #2A2A2F #0B0B0D;
    scrollbar-width: thin;
  }
`;

export const FOCUS_STYLE_ID = 'cineposto-focus-styles';

export function installFocusStyles(doc = globalThis.document) {
  if (!doc?.head || !doc.createElement) return () => {};
  if (doc.getElementById(FOCUS_STYLE_ID)) return () => {};

  const style = doc.createElement('style');
  style.id = FOCUS_STYLE_ID;
  style.textContent = FOCUS_CSS;
  doc.head.appendChild(style);

  return () => {
    if (style.parentNode) style.parentNode.removeChild(style);
  };
}
