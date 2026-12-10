import { FOCUS_STYLE_ID, installFocusStyles } from '../focusStyles';

function fakeDocument() {
  const children = [];
  const head = {
    appendChild(element) {
      element.parentNode = head;
      children.push(element);
    },
    removeChild(element) {
      const index = children.indexOf(element);
      if (index >= 0) children.splice(index, 1);
      element.parentNode = null;
    },
  };
  const doc = {
    head,
    createElement(tag) {
      return { tag, id: '', textContent: '', parentNode: null };
    },
    getElementById(id) {
      return children.find((element) => element.id === id) || null;
    },
    children,
  };
  return doc;
}

test('installFocusStyles aggiunge un foglio con focus e selezione', () => {
  const doc = fakeDocument();
  const cleanup = installFocusStyles(doc);
  const style = doc.getElementById(FOCUS_STYLE_ID);

  expect(style).toBeTruthy();
  expect(style.textContent).toMatch(/:focus-visible/);
  expect(style.textContent).toMatch(/::selection/);

  cleanup();
  expect(doc.getElementById(FOCUS_STYLE_ID)).toBeNull();
});

test('installare due volte non duplica il foglio', () => {
  const doc = fakeDocument();
  const first = installFocusStyles(doc);
  const second = installFocusStyles(doc);

  expect(doc.children).toHaveLength(1);

  first();
  second();
});
