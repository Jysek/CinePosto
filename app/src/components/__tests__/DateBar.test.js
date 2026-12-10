import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';
import DateBar from '../DateBar';
import Colors from '../../constants/colors';
import { TOUCH } from '../../constants/theme';
import { getNext7Days, isToday, formatShortDate } from '../../utils/dates';

const LONG_DATE_OPTIONS = { weekday: 'long', day: 'numeric', month: 'long' };
const longDate = (date) =>
  new Date(`${date}T12:00:00`).toLocaleDateString('it-IT', LONG_DATE_OPTIONS);

test('la data selezionata è bianca con testo scuro', async () => {
  const today = getNext7Days()[0];
  await render(<DateBar selectedDate={today} onDateSelect={jest.fn()} />);

  const chip = screen.getByTestId(`date-chip-${today}`);
  const style = StyleSheet.flatten(chip.props.style);
  expect(style.backgroundColor).toBe(Colors.white);

  const label = screen.getByText('Oggi');
  expect(StyleSheet.flatten(label.props.style).color).toBe(Colors.dark);
});

test('le date non selezionate restano sul gradino card', async () => {
  const [today, tomorrow] = getNext7Days();
  await render(<DateBar selectedDate={today} onDateSelect={jest.fn()} />);

  const chip = screen.getByTestId(`date-chip-${tomorrow}`);
  expect(StyleSheet.flatten(chip.props.style).backgroundColor).toBe(Colors.card);
});

test('«Oggi» porta un punto rosso, non un riempimento rosso', async () => {
  const today = getNext7Days()[0];
  await render(<DateBar selectedDate={today} onDateSelect={jest.fn()} />);

  const dot = screen.getByTestId('date-chip-today-dot');
  expect(StyleSheet.flatten(dot.props.style).backgroundColor).toBe(Colors.primary);
  // Il chip selezionato resta bianco: il rosso è solo l'indicatore.
  expect(StyleSheet.flatten(screen.getByTestId(`date-chip-${today}`).props.style).backgroundColor)
    .toBe(Colors.white);
});

test('ogni chip è un bottone con etichetta estesa e stato selezionato', async () => {
  const [today, tomorrow] = getNext7Days();
  await render(<DateBar selectedDate={today} onDateSelect={jest.fn()} />);

  const todayChip = screen.getByTestId(`date-chip-${today}`);
  expect(todayChip.props.accessibilityRole).toBe('button');
  expect(todayChip.props.accessibilityLabel).toBe(`Oggi, ${longDate(today)}`);
  expect(todayChip.props.accessibilityState).toEqual({ selected: true });

  const tomorrowChip = screen.getByTestId(`date-chip-${tomorrow}`);
  expect(tomorrowChip.props.accessibilityLabel).toBe(
    `${formatShortDate(tomorrow)}, ${longDate(tomorrow)}`
  );
  expect(tomorrowChip.props.accessibilityState).toEqual({ selected: false });
  expect(isToday(tomorrow)).toBe(false);
});

test('il target del chip è almeno 44 e la pressione sceglie la data', async () => {
  const [today, tomorrow] = getNext7Days();
  const onDateSelect = jest.fn();
  await render(<DateBar selectedDate={today} onDateSelect={onDateSelect} />);

  const chip = screen.getByTestId(`date-chip-${tomorrow}`);
  expect(StyleSheet.flatten(chip.props.style).minHeight).toBeGreaterThanOrEqual(TOUCH.mobile);

  await fireEvent.press(chip);
  expect(onDateSelect).toHaveBeenCalledWith(tomorrow);
});
