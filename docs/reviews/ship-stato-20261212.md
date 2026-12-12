# Referto - File della ship, ciclo `ship-stato-20261212` (2026-12-12)

**Verdetto**: PASS
**Oggetto**: diff `196562f..553479a` (piano, `docs/release-v1.md`, `docs/product.md`,
`docs/stato-e-diario.md`) più le fix P2 accettate in `docs/release-v1.md`, `docs/product.md` e
`docs/deploy.md`. Nessun codice toccato.
**Gate**: documenti - `git diff --check` exit 0; fatti verificati su codice, CI e produzione (tabella
sotto). Nessun test di codice: il ciclo non tocca package.
**Base**: `196562f` (piano); HEAD revisionato `553479a`; fix P2 sopra.

## Angoli

| Angolo | Agente | Verdetto | Finding |
|---|---|---|---|
| Correttezza e sicurezza/dati | `reviewer` | PASS | 3 P2 |
| Coerenza col brief | `reviewer-contract` | PASS | 2 P2 (uno in comune) |

Nessun P0/P1. I quattro P2 unici sono chiusi prima del commit di chiusura.

## Finding

- P2 | `docs/release-v1.md:17` | La condizione 2 diceva «300 sale su 15 regioni **nel registro**»:
  il registro ha 849 voci su 20 regioni, quindi alla lettera era già soddisfatta e il soft launch
  non sarebbe giustificato. | Fix: «300 sale **coperte** su 15 regioni». | CHIUSO
- P2 | `docs/release-v1.md:133,145` | «849 sale verificate, ma 792 sono `pending`» non tornava: le
  849 voci sono 30 coperte + 8 escluse + 19 stagionali + 792 in attesa, e le `pending` hanno
  `verified_at: null`. | Fix: i quattro numeri sommano a 849; la riga della board dice «849 sale
  nel registro su 20 regioni (30 coperte)». | CHIUSO
- P2 | `docs/release-v1.md:138`, `docs/stato-e-diario.md:23`, `docs/deploy.md:3-8` | La board
  citava la release v19 / immagine `deployment-01M9JTFVZTAAPP6GYR7N4XX46V`, ma `docs/deploy.md`
  registrava solo la v18 / `deployment-01M9JP4R5M1X34DBJWG3CEQ4DE`: la prova del redeploy non
  stava nel repo. | Fix: `docs/deploy.md` cita entrambi i deploy e dichiara la v19 in produzione;
  prova in «Prova Fly» sotto. | CHIUSO
- P2 | `docs/product.md:35` | Il perimetro diceva «99 $/anno Apple» mentre §10 e `release-v1.md`
  parlano di 150 €. Scostamento preesistente. | Fix: «budget di circa 150 € tra Apple e Google». |
  CHIUSO

## Verifiche positive

- I tre file del perimetro sono gli unici toccati; `README.md`, `docs/problemi-aperti.md`,
  `AGENTS.md`, `NOTICE` e il codice sono invariati.
- Conteggi: 296 backend + 735 scraper + 260 app + 16 deploy = 1.307; Playwright 68 (66+2);
  `expo-doctor` 20/20. CI e Publish images verdi su `69de8b1`.
- Registro: 849 voci, 30 coperte su 4 regioni (26 Umbria, 2 Lombardia, 1 Veneto, 1 Sardegna),
  8 escluse, 19 stagionali, 792 in attesa. Somma 849.
- U1/U2 chiusi: `TITOLARE` (25), `TITOLARE_CITTA` (26), `EMAIL_CONTATTO` (30) in
  `app/src/constants/legal.js`; privacy 1.2. U3 `RIMANDATO`; `v1-ricavi` e `v1-store` con passi
  `TODO` nei rispettivi piani.
- Stati del piano coerenti con i commit: passo 0 `196562f`, passi 1-2 `2467013`, passo 3
  `553479a`.
- Riferimenti incrociati coerenti tra board, prodotto e stato; nessuna decisione di prodotto
  nuova (P1-P14 invariati).

## Prova Fly

```text
$ flyctl releases --app cineposto
v19  complete  Release  Cestelli  2026-12-11T15:11:34Z
v18  complete  Release  Cestelli  2026-12-11T13:56:27Z
$ flyctl image show --app cineposto
deployment-01M9JTFVZTAAPP6GYR7N4XX46V
$ flyctl status --app cineposto
app 80ee113b137e28  version 19  region fra  started  last updated 2026-12-11T15:11:45Z
```

La produzione serve quindi la v19 (fix del registro); i fix del 12 dicembre non sono deployati.
La verifica live del `reviewer` conferma `latest_scraped_at=2026-12-11T15:18:34Z`, 30 cinema,
2159 spettacoli, `is_stale=false`, copy e manifest ancora «Umbria».

## Coda del gate

```text
git diff --check                  -> exit 0
gh run list (69de8b1)             -> success (CI e Publish images)
python (cinemas_master.json)      -> 849 voci, 30 coperte, 792 pending
fly releases / image show         -> v19 JTF in produzione
```

## Nota di processo

Le fix P2 sono state applicate dal padre nella lane `lane-docs` del piano approvato («un solo
scrittore: il padre», solo documenti), non da un `worker`: non c'era codice da isolare. Gli agenti
di review erano in sola lettura.
