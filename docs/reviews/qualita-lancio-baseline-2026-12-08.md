# Baseline - Qualità, design e lancio

> Misurata l'`2026-12-11` su `main` (`7d42892`), **prima** di qualsiasi modifica all'interfaccia.
> Piano: [`../briefs/v1-qualita-lancio/plan.md`](../briefs/v1-qualita-lancio/plan.md), passo 1.
> Backend locale Docker (`:8000`) con il dataset del `2026-12-09`; export web statico
> (`npx expo export --platform web`) servito da `scripts/serve-web.mjs` su `:3000`.

## Configurazione delle misure

| Voce | Valore |
|---|---|
| Macchina | Windows 11, Node `24.22.1`, npm `11.19.1` |
| Browser | Chromium 1255 (Playwright), headless |
| Lighthouse | `13.8.0`, `--throttling-method=simulate`; mobile `--form-factor=mobile`; desktop `--preset=desktop` |
| LCP con dati | Playwright + CDP: 4G simulato (1,6 Mbps down / 750 kbps up, latenza 150 ms), CPU 4×, due run, si prende il peggiore |
| axe | `axe-core` 4.x, tag `wcag2a/wcag2aa/wcag21a/wcag21aa`, iniettato **dopo** il render dei dati, viewport 390×844 |
| Scansione | `/` first-run (invito città), Home con Perugia, dettaglio film, `/cinema/uci-perugia` |

## I quattro numeri della baseline

### 1. Lighthouse

| Metric | Mobile run 1 | Mobile run 2 | Desktop |
|---|---:|---:|---:|
| Performance | **0,56** | 0,70 | **0,97** |
| LCP | **6,30 s** | 6,28 s | 1,15 s |
| FCP | 0,61 s | 0,61 s | 0,16 s |
| TBT | **811 ms** | 293 ms | 6 ms |
| CLS | 0,01 | 0,00 | 0,00 |
| Accessibility | 0,95 | 0,95 | 0,95 |
| Best practices | 0,96 | 1,00 | 0,96 |
| SEO | 0,83 | 0,83 | 0,83 |

Mobile è il caso che conta: si prende il **peggiore** dei due run (`0,56`; LCP `6,30 s`;
TBT `811 ms`). Il desktop passa già il criterio LCP.

**LCP della Home con dati** (non first-run, Playwright/CDP 4G + CPU 4×): run 1 `8,39 s`,
run 2 `10,39 s` → **peggiore 10,39 s**. FCP `6,00 s`. Budget: `< 2,5 s`.

### 2. axe sulle tre schermate

Tutte le violazioni trovate sono `impact: serious`; zero `critical`.

| Schermata | Regole | Nodi | Dettaglio |
|---|---:|---:|---|
| Home | 2 | 4 | `color-contrast` (3 nodi: link del footer su `surface`), `label-content-name-mismatch` (1: chip città con `accessibilityLabel="Cambia città"` e testo visibile "Perugia") |
| Dettaglio film | 2 | 4 | `color-contrast` (4 nodi: dettagli orario `#808080` su card, link footer) |
| Località | 2 | 11 | `color-contrast` (10 nodi: indirizzi `#808080` su `surface`, link footer, testo rosso su card), `label-content-name-mismatch` (1: chip città) |

Totale: **19 nodi serious** su 3 schermate. Le violazioni `color-contrast` riguardano i
grigi `#808080` su `#1f1f1f`/`#2b2b2b` e il rosso `#E50914` usato come testo piccolo su
fondo scuro. I rapporti esatti sono calcolati in [`../app/design.md`](../app/design.md).

### 3. Etichette e testID presenti

Conteggio sul codice sorgente (`app/src/`, esclusi i test):

| Indicatore | Prima |
|---|---:|
| `accessibilityLabel` | **22** |
| `accessibilityRole` | 28 |
| `testID` | **38** |

Il criterio del passo 8 chiede almeno **+20** `accessibilityLabel`: target `>= 42`.

### 4. Peso del bundle e richieste

| Voce | Valore |
|---|---:|
| `app/dist` totale su disco | 2.137 KB (37 file) |
| Bundle JS iniziale | 1.024 KB raw / 1.049 KB transfer |
| Font Ionicons | 381 KB |
| Logo nell'export | 61 KB (`logo.png`), 51 KB (`logo_header.png`) |
| Richieste al primo load (Lighthouse) | **4** (HTML, JS, logo, favicon) |
| Trasferimento totale primo load | **1.100 KiB** |

Il bundle iniziale è il collo di bottiglia: un solo chunk da ~1 MB, parsato anche su 4G.
Nessun code splitting; mappa, dettaglio e testi legali sono nel bundle iniziale.

## Numeri dei test al momento della baseline

| Suite | Test |
|---|---:|
| App (`cd app && npm test`) | **161** (21 suite) |
| Backend (`make test`) | **287** |
| Scraper (`make test-scraper`) | **728** (1 `xfail` noto) |
| E2E Playwright | da contare al gate (config: 2 project, mobile + desktop) |

I documenti dichiarano ancora numeri vecchi (README `647`, Makefile backend `114`): il passo 11
li allinea all'output reale.

## Cosa la baseline dice al design

1. La Home mobile non ha un LCP accettabile: splash, bundle unico e poster di sfondo a piena
   larghezza pesano più di ogni altra cosa. Il criteri `LCP < 2,5 s` richiede code splitting,
   splash web più corto e nessuna immagine di sfondo sopra la piega.
2. I contrasti non passano AA per i testi secondari e per il rosso usato come testo. Non è un
   problema di "atmosfera": è un problema di luminanza.
3. I link del footer (`#E50914` su `#1f1f1f`) e gli indirizzi (`#808080` su `#1f1f1f`) sono i
   nodi più ripetuti: cambiarli system-wide risolve la maggior parte delle violazioni.
4. La mappa usa lo stile chiaro `liberty` dentro un'app scura: è il primo stacco visivo da
   correggere nella direzione "true-black flat".
5. Non esiste uno stato `offline` in-app: c'è solo la pagina `offline.html` del service worker.

## Limiti dichiarati

- Nessun telefono fisico: target tattili e accessibilità nativa si verificano su web
  (390×844) e con i test di componente; il limite resta nel diario.
- Lighthouse misura una macchina locale con backend locale, non la produzione: i numeri
  servono al confronto prima/dopo, non come promessa assoluta.
- axe è eseguito sull'export web con dati reali dal backend locale, non sulla pagina vuota.
- Le immagini cross-origin non espongono `transferSize` per Resource Timing: il peso dei
  poster è misurato separatamente con `HEAD` sulle URL della griglia.
