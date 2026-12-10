// Sul web React Navigation tiene montate le schermate inattive e le marca
// `aria-hidden="true"`, ma lascia i loro controlli nel tab order. `inert`
// chiude quel buco: la schermata nascosta non è più raggiungibile da tastiera
// né dallo screen reader. Osserviamo i cambi di `aria-hidden` per applicarlo
// e toglierlo quando una schermata torna visibile.
export const HIDDEN_SCREEN_SELECTOR = '[aria-hidden="true"]';

export function markHiddenScreensInert(doc = globalThis.document) {
  if (!doc?.querySelectorAll) return 0;
  let changed = 0;

  doc.querySelectorAll(HIDDEN_SCREEN_SELECTOR).forEach((element) => {
    if (!element.hasAttribute('inert')) {
      element.setAttribute('inert', '');
      changed += 1;
    }
  });

  doc.querySelectorAll('[inert]').forEach((element) => {
    if (element.getAttribute('aria-hidden') !== 'true') {
      element.removeAttribute('inert');
      changed += 1;
    }
  });

  return changed;
}

export function installInertGuard(doc = globalThis.document) {
  if (!doc?.body || typeof globalThis.MutationObserver !== 'function') {
    return () => {};
  }

  markHiddenScreensInert(doc);

  const observer = new globalThis.MutationObserver(() => {
    markHiddenScreensInert(doc);
  });
  observer.observe(doc.body, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ['aria-hidden'],
  });

  return () => observer.disconnect();
}
