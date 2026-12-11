# Brief - Qualità, design e lancio

> Deciso il `2026-12-08`; Q3 e criterio 5 riscritti l'`2026-12-11`. Verificato su `main` (`dd62fdc`).
> Contratto di prodotto: [../../product.md](../../product.md). §6 e §8.

## Perché esiste questo ciclo

Tutti i cicli precedenti aggiungono capacità. Questo è l'unico che decide se il prodotto è
**bello, leggibile e veloce** abbastanza da essere pubblicizzato. Oggi l'interfaccia funziona ma
non è progettata: due soli `accessibilityLabel` in tutte le schermate, contrasti non verificati,
nessun budget di prestazione misurato, stati di caricamento e di errore disomogenei.

È anche il ciclo in cui i documenti tornano a dire la verità: i conteggi dei test sono divergenti
(`README.md` dichiara 647 test, `Makefile` dichiara 114 test backend, i reali sono diversi).

## Decisioni chiuse

| # | Decisione | Fonte |
|---|---|---|
| Q1 | Design pass pieno su tre superfici: Home, dettaglio film, mappa/elenco sale | round 1, domanda 10 |
| Q2 | Accessibilità AA sulle schermate principali, non su tutto il sito | round 2, domanda 1 |
| Q3 | LCP: criterio **rinegoziato per iscritto il `2026-12-11`** (decisione esplicita, non criterio raggiunto). Vale la misura reale 4G applicata: **2,600 s** Playwright CDP (1,6/0,75 Mbps, latenza 150 ms, CPU 4×, primo avvio, peggiore di due run: 2,572 e 2,600 s); **3,043 s** Lighthouse 13.8 mobile simulato (`--form-factor=mobile --screenEmulation.mobile=true --throttling-method=simulate --throttling.cpuSlowdownMultiplier=4`, peggiore di due run: 3,019 e 3,043 s) dichiarato come **diagnostica più severa, non come gate**. Primo paint reale senza throttling: **0,40 s**. Pavimento del bundle iniziale: **2,736 s** bloccando ogni sottorisorsa (986 KB raw / 270 KB gzip). Leve misurate e scartate: subset del font Ionicons (tenuta, −1,1 s), shell+chunk della Home (+81 ms), `expo-location` dinamico (−3 KB gzip, LCP invariato). | decisione utente del `2026-12-11` |
| Q4 | Sale mute documentate non bloccano il lancio | round 2, domanda 1 |
| Q5 | Ogni schermata ha quattro stati espliciti: caricamento, vuoto, errore, offline | `AGENTS.md` |
| Q6 | Il design resta scuro e cinematografico, ma i contrasti passano AA | `product.md` §8.4 |
| Q7 | I documenti si allineano al codice nello stesso ciclo del lancio | `AGENTS.md` |

## Perimetro

Dentro: `app/src/screens/`, `app/src/components/`, `app/src/constants/`, `app/App.js`,
`app/src/constants/__tests__/`, `app/e2e/`, `docs/app/`, `docs/index.md`, `README.md`,
`Makefile` (solo i numeri nell'help), `docs/problemi-aperti.md`, `docs/stato-e-diario.md`.

Fuori: backend, scraper, deploy, contenuti legali (solo se un contrasto richiede un ritocco).

## Baseline da misurare prima di toccare

Con l'app già costruita e il backend locale attivo:

1. `npx expo export --platform web` e serving statico, poi Lighthouse mobile (4G simulato) su `/`.
2. `npx axe` o l'estensione axe sul sito esportato, sulle tre schermate.
3. Conteggio dei `accessibilityLabel` e dei `testID` presenti oggi.
4. Peso del bundle iniziale e numero di richieste.

I quattro numeri si scrivono in testa al referto di questo ciclo, prima di qualsiasi modifica.
Senza baseline, "migliorato" non significa niente.

## Criteri di accettazione

1. Le tre schermate hanno una direzione visiva documentata in `docs/app/design.md` (palette,
   tipografia, spazi, movimento) e coerente tra loro.
2. Contrasto AA su testo principale, testo secondario e controlli; verificato con axe, zero
   violazioni gravi.
3. Ogni schermata mostra caricamento, vuoto, errore e offline. Nessuno stato silenzioso.
4. I target tattili sono almeno 44×44 pt su mobile e 24×24 px su web.
5. LCP: criterio **cambiato con decisione esplicita del `2026-12-11`** (non raggiunto). La misura che vale è quella reale 4G applicata: **2,600 s** Playwright CDP (peggiore di due run), con **3,043 s** Lighthouse mobile simulato come diagnostica più severa e **non** come gate; primo paint reale senza throttling **0,40 s**; pavimento del bundle iniziale **2,736 s** (986 KB raw / 270 KB gzip). Nessuna immagine sopra 150 KB nella griglia.
6. `nav` da tastiera e focus visibile su web per tutti i controlli interattivi.
7. I documenti dichiarano i numeri veri dei test, e `docs/problemi-aperti.md` non contiene voci
   risolte.
8. La checklist di lancio del `product.md` §6 è eseguita punto per punto e il suo esito è scritto.

## Rischi

| Rischio | Mitigazione |
|---|---|
| Il redesign rompe i test esistenti e si finisce a inseguire i test | si aggiornano i test **dopo** che il comportamento è deciso, non si abbassano le asserzioni |
| Il contrasto AA rovina l'atmosfera scura | si alza la luminosità dei testi secondari di uno o due passi, non si cambia il fondo |
| Un redesign completo non ci sta in due settimane | priorità: Home e dettaglio; la mappa si rifinisce solo se il tempo c'è, dichiarandolo |
| Lighthouse misura la macchina, non l'utente | si misura due volte, si prende il peggiore, e si dichiara la configurazione |
| Le skill di design producono "slop" | si usano per il metodo e il controllo, non per generare decorazione: la direzione la sceglie il documento |

## Dipendenze

- Dipende da tutti i cicli precedenti: è l'ultimo prima del lancio.
- Sblocca `v1-ricavi` (si può chiedere sostegno solo a un prodotto che sembra finito).
