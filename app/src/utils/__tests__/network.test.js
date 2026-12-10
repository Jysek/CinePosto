import { renderHook, act } from '@testing-library/react-native';
import { isOfflineNow, useNetworkStatus } from '../network';

test('isOfflineNow riconosce navigator.onLine false', () => {
  expect(isOfflineNow({ onLine: false })).toBe(true);
  expect(isOfflineNow({ onLine: true })).toBe(false);
  expect(isOfflineNow({})).toBe(false);
});

test('il hook parte offline se la rete è già assente', async () => {
  const original = globalThis.navigator;
  Object.defineProperty(globalThis, 'navigator', {
    configurable: true,
    value: { onLine: false },
  });
  const { result } = await renderHook(() => useNetworkStatus());
  expect(result.current).toBe(true);
  Object.defineProperty(globalThis, 'navigator', {
    configurable: true,
    value: original,
  });
});

test('il hook segue gli eventi online e offline', async () => {
  const listeners = {};
  const originalAdd = globalThis.addEventListener;
  const originalRemove = globalThis.removeEventListener;
  globalThis.addEventListener = (type, callback) => {
    listeners[type] = callback;
  };
  globalThis.removeEventListener = (type, callback) => {
    if (listeners[type] === callback) delete listeners[type];
  };

  const { result } = await renderHook(() => useNetworkStatus());
  expect(result.current).toBe(false);

  await act(async () => {
    listeners.offline();
  });
  expect(result.current).toBe(true);

  await act(async () => {
    listeners.online();
  });
  expect(result.current).toBe(false);

  globalThis.addEventListener = originalAdd;
  globalThis.removeEventListener = originalRemove;
});
