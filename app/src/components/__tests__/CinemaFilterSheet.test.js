// Test del bottom sheet del filtro per cinema. Descrivono cio' che l'utente
// vede e fa: quante righe trova, come filtra la ricerca, cosa succede al tocco.
// RNTL 14 rende in modo asincrono: ogni render va atteso prima delle query.
import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react-native';
import CinemaFilterSheet from '../CinemaFilterSheet';

// Le 26 sale reali, con i valori che arrivano dall'API (slug, nome, citta').
const CINEMAS = [
  { slug: 'postmodernissimo', name: 'PostModernissimo', city: 'Perugia' },
  {
    slug: 'the-space-corciano',
    name: 'The Space Cinema Corciano',
    city: 'Corciano',
  },
  { slug: 'the-space-terni', name: 'The Space Cinema Terni', city: 'Terni' },
  { slug: 'uci-perugia', name: 'UCI Cinemas Perugia', city: 'Perugia' },
  { slug: 'cinema-zenith', name: 'Cinema Zenith', city: 'Perugia' },
  {
    slug: 'nuovo-cinema-castello',
    name: 'Nuovo Cinema Castello',
    city: 'Citta di Castello',
  },
  {
    slug: 'cinema-teatro-concordia',
    name: 'Cinema Teatro Concordia',
    city: 'Marsciano',
  },
  { slug: 'cinema-metropolis', name: 'Cinema Metropolis', city: 'Umbertide' },
  { slug: 'cinema-esperia', name: 'Cinema Esperia', city: 'Bastia Umbra' },
  {
    slug: 'cinema-nido-dell-aquila',
    name: "Cinema Nido dell'Aquila",
    city: 'Todi',
  },
  { slug: 'cinema-melies', name: 'Nuovo Cinema Melies', city: 'Perugia' },
  {
    slug: 'sant-angelo-cinematografo',
    name: "Sant'Angelo Cinematografo",
    city: 'Perugia',
  },
  {
    slug: 'multisala-politeama-clarici',
    name: 'Multisala Politeama',
    city: 'Foligno',
  },
  {
    slug: 'multisala-supercinema-clarici',
    name: 'Multisala Supercinema',
    city: 'Foligno',
  },
  { slug: 'cinema-astra-gubbio', name: 'Cinema Astra Gubbio', city: 'Gubbio' },
  {
    slug: 'cinema-caporali',
    name: 'Nuovo Cinema Caporali',
    city: 'Castiglione del Lago',
  },
  { slug: 'cinema-sala-frau', name: 'Cinema Sala Frau', city: 'Spoleto' },
  { slug: 'cinema-sala-pegasus', name: 'Cinema Sala Pegasus', city: 'Spoleto' },
  { slug: 'cinema-monicelli', name: 'Cinema Mario Monicelli', city: 'Narni' },
  {
    slug: 'cinema-don-bosco',
    name: 'Cinema Teatro Don Bosco',
    city: 'Gualdo Tadino',
  },
  { slug: 'multisala-corso', name: 'Multisala Corso Orvieto', city: 'Orvieto' },
  {
    slug: 'politeama-lucioli',
    name: 'Cityplex Politeama Lucioli',
    city: 'Terni',
  },
  {
    slug: 'nuovo-cinema-carpine',
    name: 'Nuovo Cinema Carpine',
    city: 'Magione',
  },
  {
    slug: 'cinema-teatro-astra-san-giustino',
    name: 'Cinema Teatro Astra',
    city: 'San Giustino',
  },
  { slug: 'cinema-ed-lewis', name: 'Sala Cinema Ed Lewis', city: 'Montone' },
  { slug: 'cinema-ridotto-assisi', name: 'Cinema al Ridotto', city: 'Assisi' },
];

// 8 sale hanno spettacoli nella data scelta; le altre 18 sono mute.
const WITH_SHOWINGS = new Set([
  'postmodernissimo',
  'the-space-corciano',
  'the-space-terni',
  'uci-perugia',
  'cinema-zenith',
  'cinema-melies',
  'multisala-politeama-clarici',
  'cinema-sala-frau',
]);

function renderSheet(props = {}) {
  return render(
    <CinemaFilterSheet
      visible
      cinemas={CINEMAS}
      selectedSlug={null}
      cinemasWithShowings={WITH_SHOWINGS}
      onSelect={jest.fn()}
      onClose={jest.fn()}
      {...props}
    />
  );
}

test("a pannello aperto elenca le 26 sale piu' la riga 'Tutti i cinema'", async () => {
  await renderSheet();

  expect(screen.getAllByTestId('cinema-filter-row')).toHaveLength(27);
});

test('cercando Terni restano la riga fissa e i 2 cinema di Terni', async () => {
  await renderSheet();

  await fireEvent.changeText(
    screen.getByTestId('cinema-filter-search'),
    'Terni'
  );

  expect(screen.getAllByTestId('cinema-filter-row')).toHaveLength(3);
  expect(screen.getByText('The Space Cinema Terni')).toBeTruthy();
  expect(screen.getByText('Cityplex Politeama Lucioli')).toBeTruthy();
});

test('cercando melies senza accenti trova Nuovo Cinema Melies', async () => {
  await renderSheet();

  await fireEvent.changeText(
    screen.getByTestId('cinema-filter-search'),
    'melies'
  );

  expect(screen.getAllByTestId('cinema-filter-row')).toHaveLength(2);
  expect(screen.getByText('Nuovo Cinema Melies')).toBeTruthy();
});

test('premere una sala chiama onSelect con il suo slug', async () => {
  const onSelect = jest.fn();
  await renderSheet({ onSelect });

  await fireEvent.press(screen.getByText('Cinema Sala Frau'));

  expect(onSelect).toHaveBeenCalledWith('cinema-sala-frau');
});

test("premere 'Tutti i cinema' chiama onSelect con null", async () => {
  const onSelect = jest.fn();
  await renderSheet({ selectedSlug: 'cinema-melies', onSelect });

  await fireEvent.press(screen.getByText('Tutti i cinema'));

  expect(onSelect).toHaveBeenCalledWith(null);
});

test("una sala senza spettacoli mostra l'etichetta (nessun orario)", async () => {
  await renderSheet();

  // 26 sale meno le 8 con spettacoli restano mute.
  expect(screen.getAllByText('(nessun orario)')).toHaveLength(18);
});

test('a pannello chiuso non resta nulla a schermo', async () => {
  await renderSheet({ visible: false });

  expect(screen.queryAllByTestId('cinema-filter-row')).toHaveLength(0);
});
