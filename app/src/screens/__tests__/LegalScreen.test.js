// Test della schermata legale: il parametro di rotta sceglie il documento, con
// ripiego sulla privacy; ogni pagina mostra titolo, sezioni, versione e
// contatto. Niente snapshot: si verifica cio' che l'utente vede.
import React from 'react';
import { render, screen, fireEvent, within } from '@testing-library/react-native';
import LegalScreen, { formatLegalDate, isValidEmail } from '../LegalScreen';
import {
  PRIVACY_SECTIONS,
  PRIVACY_VERSION,
  LEGAL_LAST_UPDATED,
  EMAIL_CONTATTO,
} from '../../constants/legal';

// La schermata legge il documento dal parametro `section` della rotta.
const renderPrivacy = () =>
  render(
    <LegalScreen
      route={{ params: { section: 'privacy' } }}
      navigation={{ goBack: jest.fn() }}
    />
  );

test('rende la privacy policy con tutte le dieci sezioni', async () => {
  await renderPrivacy();

  expect(screen.getByTestId('legal-title')).toHaveTextContent('Privacy policy');

  for (const sezione of PRIVACY_SECTIONS) {
    expect(screen.getByTestId(`legal-section-${sezione.id}`)).toBeTruthy();
  }

  // Almeno un paragrafo della prima sezione e' visibile.
  expect(screen.getByText(PRIVACY_SECTIONS[0].paragraphs[0])).toBeTruthy();
});

test("rende i termini d'uso e le note legali", async () => {
  const termini = await render(
    <LegalScreen
      route={{ params: { section: 'termini' } }}
      navigation={{ goBack: jest.fn() }}
    />
  );
  expect(termini.getByTestId('legal-title')).toHaveTextContent("Termini d'uso");
  expect(termini.getByTestId('legal-section-marchi')).toBeTruthy();

  const note = await render(
    <LegalScreen
      route={{ params: { section: 'note' } }}
      navigation={{ goBack: jest.fn() }}
    />
  );
  expect(note.getByTestId('legal-title')).toHaveTextContent('Note legali');
  expect(note.getByTestId('legal-section-rimozione')).toBeTruthy();
});

test('senza parametro di rotta mostra la privacy policy', async () => {
  const view = await render(
    <LegalScreen route={{}} navigation={{ goBack: jest.fn() }} />
  );

  expect(view.getByTestId('legal-title')).toHaveTextContent('Privacy policy');
});

test('mostra la versione e la data scritta in italiano', async () => {
  const view = await renderPrivacy();

  const versione = view.getByTestId('legal-version');
  // Il testo della riga unisce versione e data: qui interessa che entrambe
  // siano dentro `legal-version`.
  expect(versione.props.children).toContain(`Versione ${PRIVACY_VERSION}`);
  expect(versione.props.children).toContain(formatLegalDate(LEGAL_LAST_UPDATED));
});

test('con un contatto vero mostra il link email e nessuna nota', async () => {
  const view = await renderPrivacy();

  const contatto = view.getByTestId('legal-contact');
  expect(within(contatto).getByText(EMAIL_CONTATTO)).toBeTruthy();
  expect(within(contatto).getByRole('link')).toBeTruthy();
  expect(within(contatto).queryByText(/pubblicato/)).toBeNull();
});

test('il bottone indietro chiama goBack', async () => {
  const goBack = jest.fn();
  const view = await render(
    <LegalScreen
      route={{ params: { section: 'privacy' } }}
      navigation={{ goBack }}
    />
  );

  await fireEvent.press(view.getByLabelText('Torna indietro'));

  expect(goBack).toHaveBeenCalled();
});

test('formatLegalDate scrive la data in italiano', () => {
  expect(formatLegalDate('2026-12-08')).toBe('8 dicembre 2026');
  // Un input non valido torna invariato, mai 'undefined'.
  expect(formatLegalDate('non-una-data')).toBe('non-una-data');
});

test('isValidEmail accetta un indirizzo e rifiuta il segnaposto', () => {
  expect(isValidEmail('a@b.it')).toBe(true);
  expect(isValidEmail('da-definire')).toBe(false);
  expect(isValidEmail('')).toBe(false);
});
