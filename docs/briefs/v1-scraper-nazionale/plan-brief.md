# Brief - Scraper alla scala nazionale

> Deciso il `2026-12-08`. Verificato su `main` (`d82b111`).
> Contratto di prodotto: [../../product.md](../../product.md). Decisioni P11, R3, R4.

## Perché esiste questo ciclo

Lo scraper è scritto per 26 sale: 26 import, una lista di 26 istanze in `main.py`, un dizionario
di 26 indirizzi in `config.py`, e un connettore per cinema. A 400 sale questo non regge, e
soprattutto non regge il **tempo**: una run unica che visita 400 siti in sequenza non finisce
entro l'alba.

Servono tre cose, in quest'ordine: un **registro** che dice chi è coperto da chi, un **runner a
lotti** con un tetto di tempo, e un numero di connettori che non cresca con il numero di sale.
La leva è la piattaforma: molte sale usano lo stesso gestionale di biglietteria, e un connettore
per piattaforma copre decine di cinema.

## Decisioni chiuse

| # | Decisione | Fonte |
|---|---|---|
| S1 | I connettori si registrano in un file dati, non con 26 import | `product.md` §6.2 |
| S2 | La run ha un tetto di tempo e si può limitare per regione o catena | `product.md` §6.4 |
| S3 | Una fonte che fallisce non blocca le altre (comportamento già esistente, da conservare) | `AGENTS.md` |
| S4 | Si parte dalle catene nazionali: una piattaforma, molte sale | round 2, domanda 3 |
| S5 | Un connettore per **piattaforma di biglietteria**, non per sala | questo brief |
| S6 | Nessun orario inventato: sala muta = lista vuota e conteggio, non errore | `product.md` §5 |
| S7 | Etica invariata: `robots.txt`, rate limit, una run al giorno, User-Agent reale | `NOTICE` |

## Perimetro

Dentro: `scraper/scraper/registry.py` (nuovo), `scraper/scraper/main.py`,
`scraper/scraper/config.py`, `scraper/scraper/connectors/platform_*.py` (nuovi),
`scraper/scraper/connectors/thespace.py`, `scraper/scraper/connectors/uci.py`,
`scraper/tests/` (test e fixture nuovi), `docs/scraper/`.

Fuori: backend, app, dati di produzione, run live non motivate.

## Come si riconosce una piattaforma

Un connettore di piattaforma è ammesso solo se:

1. almeno **5 sale** del registro usano lo stesso dominio o lo stesso schema di URL;
2. il markup o l'API è documentabile in una scheda in `docs/scraper/connettori/`;
3. i dati esposti includono data, orario, titolo e collegamento alla sala;
4. la richiesta si può fare con una GET per sala al giorno, senza login e senza aggirare
   protezioni.

Se manca una condizione, la piattaforma resta `pending` nel registro e non si scrive il connettore.

## Criteri di accettazione

1. `main.py` non importa più 26 connettori: legge il registro e istanzia ciò che trova.
2. `python -m scraper.main --once --only-region Umbria` fa la stessa cosa di oggi sulle 26 sale.
3. `--budget-seconds N` interrompe in modo pulito, scrive i risultati parziali e lo dichiara.
4. Almeno **due** piattaforme nazionali nuove sono coperte da connettore e da test con fixture.
5. La run completa sulle sale coperte resta sotto il tetto configurato e non supera una GET al
   secondo per host.
6. Il canarino offline continua a funzionare su tutte le sale del registro coperte.

## Rischi

| Rischio | Mitigazione |
|---|---|
| Il markup di una catena cambia e il connettore si rompe in silenzio | fixture committate + test di struttura + canarino che verifica i marcatori |
| Una piattaforma blocca gli IP datacenter (come The Space) | il connettore dichiara il ripiego; se non c'è, la sala resta muta e lo dice |
| Il runner a lotti lascia il DB a metà | il seed parte solo dopo una run completa e valida (già così) |
| Tempo di run oltre le 09:30 (sentinella) | tetto di tempo, ordine per priorità, log per sale con durata |
| Un connettore nuovo viola `robots.txt` | controllo nel passo dedicato, con prova nel documento della scheda |

## Dipendenze

- Dipende da `v1-registro-sale` (registro con `slug`, `status`, `chain`).
- Sblocca `v1-backend-nazionale` (dati veri da importare) e `v1-app-nazionale`.
