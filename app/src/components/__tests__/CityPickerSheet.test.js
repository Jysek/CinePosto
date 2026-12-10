// Il selettore città raggruppa per regione, cerca senza accenti e delega la
// posizione al contesto: qui si verifica il comportamento visibile.
import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import CityPickerSheet from '../CityPickerSheet';

const CITIES = [
  { city: 'Perugia', region: 'Umbria', count: 5 },
  { city: 'Terni', region: 'Umbria', count: 3 },
  { city: 'Roma', region: 'Lazio', count: 47 },
];

const renderSheet = (props = {}) =>
  render(
    <CityPickerSheet
      visible
      cities={CITIES}
      selected={{ city: null, region: null }}
      onSelect={jest.fn()}
      onClose={jest.fn()}
      onLocate={jest.fn()}
      {...props}
    />
  );

describe('CityPickerSheet', () => {
  test('la ricerca senza accenti trova Perugia', async () => {
    await renderSheet();

    await fireEvent.changeText(screen.getByTestId('city-picker-search'), 'perug');

    expect(screen.getByText('Perugia')).toBeVisible();
    expect(screen.queryByText('Terni')).toBeNull();
    expect(screen.queryByText('Roma')).toBeNull();
  });

  test('cerca anche per regione e tiene tutte le città del gruppo', async () => {
    await renderSheet();

    await fireEvent.changeText(screen.getByTestId('city-picker-search'), 'umbria');

    expect(screen.getByText('Perugia')).toBeVisible();
    expect(screen.getByText('Terni')).toBeVisible();
    expect(screen.queryByText('Roma')).toBeNull();
  });

  test('scegliere una città restituisce città e regione', async () => {
    const onSelect = jest.fn();
    const onClose = jest.fn();
    await renderSheet({ onSelect, onClose });

    await fireEvent.press(screen.getByText('Terni'));

    expect(onSelect).toHaveBeenCalledWith({ city: 'Terni', region: 'Umbria' });
    expect(onClose).toHaveBeenCalled();
  });

  test('la riga "Tutta la regione" restituisce lo scope regionale', async () => {
    const onSelect = jest.fn();
    await renderSheet({ onSelect });

    const regionRows = screen.getAllByTestId('city-picker-region-row');
    await fireEvent.press(regionRows[0]);

    expect(onSelect).toHaveBeenCalledWith({ city: null, region: 'Umbria' });
  });

  test('una ricerca senza risultati lo dice invece di restare vuota', async () => {
    await renderSheet();

    await fireEvent.changeText(screen.getByTestId('city-picker-search'), 'zzz');

    expect(screen.getByText('Nessuna città trovata.')).toBeVisible();
  });

  test('la posizione negata mostra un messaggio e non chiude il pannello', async () => {
    const onClose = jest.fn();
    const onLocate = jest.fn().mockResolvedValue({ ok: false, reason: 'denied' });
    await renderSheet({ onLocate, onClose });

    await fireEvent.press(screen.getByTestId('city-picker-locate'));

    await waitFor(() =>
      expect(screen.getByText(/Posizione non disponibile/)).toBeVisible()
    );
    expect(onClose).not.toHaveBeenCalled();
  });

  test('la posizione riuscita chiude il pannello', async () => {
    const onClose = jest.fn();
    const onLocate = jest
      .fn()
      .mockResolvedValue({ ok: true, scope: { city: 'Perugia', region: 'Umbria' } });
    await renderSheet({ onLocate, onClose });

    await fireEvent.press(screen.getByTestId('city-picker-locate'));

    await waitFor(() => expect(onClose).toHaveBeenCalled());
  });

  test('catalogo non disponibile: lo dice e offre di riprovare', async () => {
    const onRetry = jest.fn();
    await renderSheet({ cities: [], catalogStatus: 'error', onRetry });

    expect(screen.getByText('Elenco delle città non disponibile.')).toBeVisible();
    await fireEvent.press(screen.getByTestId('city-picker-retry'));
    expect(onRetry).toHaveBeenCalled();
  });
});
