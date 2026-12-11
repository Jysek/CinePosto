# Documentazione CinePosto

Aggregatore della programmazione dei cinema italiani (il prodotto è nazionale: la copertura di
oggi parte dalle 26 sale dell'Umbria e dalle 4 sale di piattaforma del registro): uno scraper
Python raccoglie i palinsesti, un backend FastAPI li serve via REST, un'app React Native (Expo) li
mostra su web, iOS e Android e il web è installabile come PWA (manifest, service worker, pagina
offline). Nessuna registrazione utente.

> Questa cartella racconta **cosa il progetto è oggi**, non la sua storia. Se un capitolo
> contraddice il codice, vince il codice e il capitolo si corregge. Ogni documento vivo dichiara in
> testa su quale commit è stato verificato; gli archivi sono esclusi da questa regola.

## Da dove cominciare

| Se sei… | Leggi in quest'ordine |
|---|---|
| L'agente che deve fare una modifica | `stato-e-diario.md` (dove siamo) → `problemi-aperti.md` (cosa è rotto) → il capitolo dell'area che tocchi |
| Nuovo nel progetto | `product.md` (cosa deve diventare) → `panoramica.md` → `development-windows.md` (oppure `development.md`) |
| Devi pianificare o riprendere un lavoro | `release-v1.md` (sprint e ordine) → `briefs/PROMPTS.md` (prompt pronti) |
| Devi lavorare sullo scraper | `scraper/architecture.md` → `scraper/copertura.md` → `scraper/piattaforme.md` → `scraper/connettori/README.md` |
| Devi lavorare sul backend | `backend/architecture.md` → `backend/schema-mapping.md` → `backend/api.md` |
| Devi lavorare sull'app | `app/overview.md` |
| Devi mettere in produzione | `deploy.md` |

## Indice

| File | Cosa trovi | Stato |
|---|---|---|
| `stato-e-diario.md` | Dove siamo oggi e la storia delle sessioni | si aggiorna a ogni sessione |
| `problemi-aperti.md` | Cosa non funziona oggi, con la prova | si accorcia quando si risolve |
| `panoramica.md` | Il sistema da cima a fondo: flusso dei dati, componenti, decisioni | completo |
| `product.md` | Contratto di prodotto: promessa, perimetro, sostenibilità, definizione di "fatto" | si aggiorna a ogni decisione |
| `release-v1.md` | La release v1.0: sprint, dipendenze, ordine di esecuzione, cosa resta fuori | si aggiorna a ogni sprint |
| `development.md` | Setup nativo (venv + npm), test, lint, variabili d'ambiente | completo |
| `development-windows.md` | Setup su Windows con Docker, app sul telefono, firewall | completo |
| `deploy.md` | Produzione su Fly.io: macchina, volume, segreti, scraping, backup, costi; SEO a runtime, PWA e `ANALYTICS_SRC` | completo |
| `scraper/architecture.md` | Connettori, normalizzazione, Wikidata, delta, deploy systemd | completo |
| `scraper/copertura.md` | Registro nazionale delle sale: fonti, tabella per regione (totale, coperte, in attesa, escluse, stagionali), le 30 sale coperte e il dettaglio Umbria | si rigenera con il registro |
| `scraper/piattaforme.md` | Censimento delle piattaforme dei cinema: metodo, campione di 50 sale, piattaforme con almeno 5 sale e scelta dei connettori | si rigenera con il censimento |
| `scraper/data/platform_census.json` | Dato versionato del censimento: campioni, indizi di markup e aggregazione per dominio | generato da `scraper/scraper/tools/platform_census.py` |
| `scraper/data/cinemas_master.json` | Dato versionato del registro nazionale: slug, comune, provincia, coordinate, stato e fonte | generato da `scraper/scraper/tools/ingest_cinemas.py` |
| `scraper/connettori/README.md` | Come si scrive un connettore e quali esistono | completo |
| `scraper/connettori/*.md` | Schede di implementazione per connettore: le sei storiche (PostModernissimo, Zenith, Castello, Concordia, Metropolis, The Space Terni) e le diciannove sale dell'ondata 2-4 (schema.org, Clarici, HTML, CineMap) | si aggiorna a ogni sala |
| `backend/architecture.md` | Layering, modelli, endpoint | completo |
| `backend/schema-mapping.md` | Come ogni campo JSON diventa colonna (autorevole per il seed) | completo |
| `backend/api.md` | Contratto API completo e rotte web di sistema (SEO/PWA) | completo |
| `app/overview.md` | Stack, schermate (incluse le pagine legali), client API, PWA/offline, misura e avvio | completo |
| `briefs/<slug>/plan-brief.md` + `plan.md` | Contratto e piano di un ciclo di lavoro (decisioni chiuse, passi, lane) | si aggiorna durante il ciclo |
| `briefs/PROMPTS.md` | I prompt pronti da incollare per eseguire e rivedere ogni ciclo, nell'ordine | si aggiorna a ogni ciclo |
| `legal/*.md` | Copia d'archivio delle pagine legali pubblicate, con la stessa versione dell'app | si aggiorna a ogni modifica legale |
| `reviews/<slug>-<data>.md` | Referto di una review: verdetto, oggetto, gate, finding P0-P2 con `file:riga` | un file per review, non si aggiorna |
| `iss/*`, `presentazione-14-luglio.*`, `esposizione-discorsi.*` | Materiale d'esame del 14 luglio 2026 | archivio, non si aggiorna |

I cicli chiusi prima della release v1.0 (2026-12-08) stanno in `briefs/_archivio/`: restano
leggibili come storia, non si aggiornano e non sono più l'ingresso per un lavoro nuovo.

## Archivio: materiale d'esame (14 luglio 2026)

Questi documenti raccontano il progetto **così com'era all'esposizione**. Restano come archivio
storico e **non si aggiornano**: `iss/analisi-requisiti.md`, `iss/sprint-plan.md`,
`iss/progettazione-uml.md`, `presentazione-14-luglio.md` (+ `.pdf`, `.pptx`),
`esposizione-discorsi.md` (+ `.pdf`).

## Convenzioni di questa documentazione

1. **Ingresso unico**: si arriva da questo indice.
2. **Intestazione di verifica** in ogni documento vivo: `> Verificato su <commit> (<data>).`
   Il commit è quello dello stato di codice/dati che il documento descrive; se il documento
   viene aggiornato dopo, il riferimento resta l'ultima verifica dei contenuti, non il commit
   del documento stesso.
3. **Diagrammi in Mermaid**, così restano testo modificabile.
4. **Prosa** in italiano, frasi dirette, niente riempitivi. Si spiega il *perché* dove conta.
5. **Niente cronologia dentro i capitoli**: la storia sta solo in `stato-e-diario.md`.
6. **Riferimenti al codice** come `scraper/scraper/config.py`; il numero di riga solo dove serve
   come prova (problemi aperti).
