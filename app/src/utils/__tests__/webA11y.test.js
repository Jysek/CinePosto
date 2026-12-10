import {
  HIDDEN_SCREEN_SELECTOR,
  installInertGuard,
  markHiddenScreensInert,
} from '../webA11y';

function fakeElement(attributes = {}) {
  const values = { ...attributes };
  return {
    getAttribute(name) {
      return values[name] ?? null;
    },
    hasAttribute(name) {
      return Object.prototype.hasOwnProperty.call(values, name);
    },
    setAttribute(name, value) {
      values[name] = value;
    },
    removeAttribute(name) {
      delete values[name];
    },
  };
}

function fakeDocument(elements) {
  return {
    body: {},
    querySelectorAll(selector) {
      if (selector === HIDDEN_SCREEN_SELECTOR) {
        return elements.filter((element) => element.getAttribute('aria-hidden') === 'true');
      }
      if (selector === '[inert]') {
        return elements.filter((element) => element.hasAttribute('inert'));
      }
      return [];
    },
  };
}

test('marca inert solo le schermate nascoste', () => {
  const hidden = fakeElement({ 'aria-hidden': 'true' });
  const visible = fakeElement({});
  const doc = fakeDocument([hidden, visible]);

  markHiddenScreensInert(doc);

  expect(hidden.hasAttribute('inert')).toBe(true);
  expect(visible.hasAttribute('inert')).toBe(false);
});

test('toglie inert quando la schermata torna visibile', () => {
  const screen = fakeElement({ 'aria-hidden': 'true', inert: '' });
  const doc = fakeDocument([screen]);

  screen.setAttribute('aria-hidden', 'false');
  markHiddenScreensInert(doc);

  expect(screen.hasAttribute('inert')).toBe(false);
});

test('installInertGuard applica subito e osserva i cambiamenti', () => {
  const hidden = fakeElement({ 'aria-hidden': 'true' });
  const doc = fakeDocument([hidden]);
  const observe = jest.fn();
  const disconnect = jest.fn();
  const original = globalThis.MutationObserver;
  globalThis.MutationObserver = class {
    constructor(callback) {
      this.callback = callback;
    }
    observe() {
      observe();
    }
    disconnect() {
      disconnect();
    }
  };

  const cleanup = installInertGuard(doc);

  expect(hidden.hasAttribute('inert')).toBe(true);
  expect(observe).toHaveBeenCalled();
  cleanup();
  expect(disconnect).toHaveBeenCalled();

  globalThis.MutationObserver = original;
});
