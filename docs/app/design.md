# Direzione visiva - CinePosto

> Scritta l'`2026-12-11`. Vale per Home, dettaglio film, mappa/elenco sale, Cerca e shell.
> Implementazione: `app/src/constants/colors.js`, `app/src/constants/theme.js`.
> La verifica dei contrasti è un test: `app/src/constants/__tests__/colors.test.js`.

## La direzione

**True-black flat, adattata al cinema.** La stanza buia non si costruisce con gradienti e
aloni: si costruisce con tre gradini di luminosità e con il bianco che diventa protagonista.
L'elevazione è un cambio di tono, non un bordo o un'ombra. Il rosso del marchio resta
riconoscibile ma non colora i bottoni: riempie solo lo stato («Al cinema ora», errore,
preferito attivo) e i dati (colore della sala). Il controllo primario è **invertito**: bianco
pieno, testo scuro. È la mossa dealt dalla direzione `true-black-flat` (seed `146445686`),
scelta perché il prodotto si usa in una rapida occhiata serale, non in una sessione lunga.

Regola pratica: se un elemento non è **testo, stato o dato**, non è rosso.

## Palette

| Ruolo | Valore | Uso |
|---|---|---|
| `background` | `#0B0B0D` | fondo pagina, nero caldo |
| `surface` | `#151518` | card, pannelli, barra tab |
| `card` | `#202024` | pannello annidato, chip, campo di ricerca |
| `border` | `#2A2A2F` | solo filetti di separazione a 1 px |
| `overlay` | `rgba(0,0,0,0.66)` | velo dei fogli modali |
| `white` | `#FFFFFF` | testo principale e testo sul bottone rosso |
| `lightGray` | `#B9B9B7` | testo secondario |
| `gray` | `#949494` | testo attenuato, metadati, placeholder |
| `primary` | `#E50914` | riempimento di stato, bordo del preferito, dati |
| `primaryText` | `#FF5A5F` | link e testo d'accento sul fondo scuro |
| `dark` | `#0B0B0D` | testo sul bottone invertito |
| `focus` | `#FFFFFF` | anello di focus da tastiera |
| `skeleton` | `#242428` | blocchi di caricamento |

### Rapporti di contrasto calcolati (WCAG 2.2)

| Coppia | su `background` | su `surface` | su `card` |
|---|---:|---:|---:|
| `white #FFFFFF` | 19,66:1 | 18,22:1 | 16,24:1 |
| `lightGray #B9B9B7` | 10,01:1 | 9,27:1 | 8,26:1 |
| `gray #949494` | 6,48:1 | 6,01:1 | 5,35:1 |
| `primaryText #FF5A5F` | 6,44:1 | 5,97:1 | 5,32:1 |

| Coppia speciale | Rapporto | Esito |
|---|---:|---|
| `white` su `primary` (bottone rosso) | **4,79:1** | AA testo normale |
| `dark` su `white` (bottone invertito) | **19,66:1** | AAA |
| `primary` su `background` (icona/status, non testo) | **4,10:1** | AA non testuale (≥3:1) |
| `focus` su `background` | 19,66:1 | focus visibile |

Soglie: 4,5:1 per il testo normale, 3:1 per testo grande (≥24 px o ≥18,66 px bold) e per
icone/bordi/indicatori. Nessun testo sotto 4,5:1. `primary` non è mai usato come testo.

## Tipografia

Una sola famiglia: il carattere di sistema della piattaforma. Niente font scaricati: il
bundle iniziale è già il collo di bottiglia misurato, e un font remoto aggiungerebbe una
richiesta e un rischio di FOUT. La gerarchia la fanno peso, dimensione e colore.

| Token | px | Interlinea | Peso | Uso |
|---|---:|---:|---|---|
| `display` | 34 | 38 | 800 | titolo del film nel dettaglio, titolo hero |
| `title` | 26 | 30 | 800 | titolo di sezione importante |
| `heading` | 20 | 24 | 700 | titolo di pannello, «Orari per data» |
| `body` | 15 | 22 | 400 | trama, indirizzi, righe |
| `label` | 13 | 18 | 600 | chip, metadati, bottoni secondari |
| `caption` | 12 | 16 | 400 | note, fonte, stato dati |
| `micro` | 11 | 14 | 700 | solo badge di stato, mai testo corrente |

Nessun testo di contenuto sotto i 12 px. Le etichette maiuscole sono vietate; l'unica
maiuscola è il wordmark «CinePosto» e il badge «AL CINEMA ORA».

## Spazi, raggi, target

- Scala spazi: `2, 4, 8, 12, 16, 24, 32, 48` px (`SPACE` in `theme.js`).
- Margine orizzontale della pagina: 16 px su telefono, 24 px su desktop.
- Un solo gutter tra card: 12 px.
- Raggi: poster 10, card 12, bottone 10, chip 999, foglio 20.
- Target tattili: **44×44 pt** su mobile, **24×24 px** su web. Un'icona sola dentro un
  bottone ha sempre un'area di almeno 44.
- Le card non hanno bordo né ombra: si separano per gradino di tono. Il filetto a 1 px
  esiste solo tra righe di un elenco e sotto la barra tab.

## Movimento

Solo feedback, nessuna entrata animata delle schermate (regola delle app screen).

| Movimento | Durata | Dove |
|---|---:|---|
| Pressione bottone | 120 ms | opacità 0,7 |
| Hover/focus web | 180 ms | bordo o outline, mai trasformazione |
| Apertura foglio | 180 ms | scorrimento dal basso |

`prefers-reduced-motion` disattiva le transizioni non essenziali; il contenuto resta visibile.
Sul web non c'è splash: la Home è il primo paint. Su telefono resta l'animazione del logo
(500 ms di zoom, 1200 ms di pausa, 500 ms di uscita).

## Regole di stato (ogni schermata)

| Stato | Cosa vede l'utente | Componente |
|---|---|---|
| Caricamento | skeleton con la forma del contenuto, non uno spinner a schermo intero | `Skeleton` |
| Vuoto | icona, titolo, frase che dice cosa fare, azione se esiste | `EmptyState` |
| Errore | titolo, messaggio leggibile, «Riprova» e la via d'uscita (città, indietro) | `ErrorState` |
| Offline | avviso `role="alert"` in cima, dati presenti restano visibili e marcati | `OfflineNotice` |

Nessuno stato silenzioso. Un'errore di rete non diventa mai «Film non trovato»: quello è solo
un 404. Un elenco vuoto non è un errore. La sala senza orari resta nell'elenco con
«(nessun orario)».

## Schermate

### Home

- Hero alto al massimo 420 px, su telefono 320 px. Niente poster sfocato a tutto campo:
  fondo `surface`, poster nitido 112×168, titolo `display`, metadati `label`, due azioni.
- Azione primaria: «Orari», bottone invertito bianco. Secondaria: «Trailer», fantasma con
  bordo `border`.
- Barra date: chip orizzontali. Selezionata = bianco pieno, testo scuro. «Oggi» porta un
  punto rosso, non un riempimento rosso.
- Griglia: 3 colonne a 390 px, poi una in più ogni 160 px fino a 6 su desktop.
  La prima riga resta sopra la tab bar: è il vincolo che tiene il cartellone
  visibile senza scorrere. Titolo card 13 px, due righe.
- Filtro cinema: chip attiva bianca con testo scuro; il foglio è `surface` con righe a filetto.

### Dettaglio film

- Header: poster 100×150, titolo `display`, metadati `body`/`label`.
- **Sopra la piega a 390×844**: titolo, metadati e una riga di tre azioni — «Biglietti»,
  «Condividi», «Calendario». Se non c'è un URL di acquisto, «Biglietti» porta agli orari.
- Trama: 3 righe con «Leggi di più» solo se il testo sfora davvero.
- Orari: card per cinema con badge 32, nome, forma della sala, chip orario; «Aggiungi al
  calendario» è un bottone vero, non un link testo.
- Errore e 404 sono due schermate diverse.

### Mappa ed elenco sale

- Mappa scura (`https://tiles.openfreemap.org/styles/dark`) per non staccare dal tema.
- Marker della mappa 44 px di lato (target tattile; cluster 44 px di diametro); badge 28-40 px;
  iniziali scure su cerchio bianco con bordo del colore della sala.
- Pannello elenco `surface`, massimo 55% dell'altezza, righe con stella 44×44.
- Filtro «Solo preferiti»: attivo = bianco pieno, testo scuro.
- Cluster sopra 60 sale, senza creare centinaia di nodi DOM.

### Cerca

- Campo di ricerca `card`, 44 px, icona e pulsante «Pulisci» con etichetta.
- Risultati con poster 45×67, titolo `body`, cinema `primaryText`.
- Vuoto, errore e offline espliciti; il focus da tastiera è visibile.

### Shell

- Tab bar `surface`, altezza 64 + safe area, etichette 12 px, attivo bianco, inattivo
  `gray`. L'icona attiva è piena, non colorata di rosso.
- Su web: outline bianco 2 px con offset 2 su ogni elemento interattivo, da tastiera.
- Footer legale: link `primaryText` su `surface` (5,97:1), 44 px di area.

## Divieti

- Niente gradienti decorativi, glow, vetro, ombre su card a riposo.
- Niente rosso come testo corrente, né su bottoni primari pieni (bianco su rosso solo per
  lo stato «Al cinema ora»).
- Niente bordi sopra 1 px su card e righe.
- Niente emoji al posto delle icone (Ionicons è l'unico set).
- Niente numeri o colori fuori da `colors.js` e `theme.js`.
- Niente testo corrente sotto 12 px, né grigio sotto 4,5:1.

## Verifica

1. `cd app && npm test` — i test di `colors.test.js` e `theme.test.js` calcolano i rapporti.
2. axe sull'export web dopo il render dei dati, tre schermate: zero violazioni serious.
3. Playwright a 390×844 e 1280×800: target ≥44/24, focus visibile, stati espliciti.
4. LCP: criterio **rinegoziato per iscritto il `2026-12-11`**, non raggiunto. Vale la misura reale
   4G applicata: **2,600 s** Playwright CDP (1,6/0,75 Mbps, latenza 150 ms, CPU 4×, primo avvio,
   peggiore di due run); **3,043 s** Lighthouse mobile simulato come diagnostica più severa, non
   come gate. Primo paint reale senza throttling: **0,40 s**.
