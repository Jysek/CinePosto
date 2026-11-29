# Brief — Metadati dalle sale (copertine, trame, titoli, durata/regia)

> Verificato su `main` (9e9bd68) il 2026-11-30.

## Obiettivo

In produzione ogni film delle 8 sale mostra **la copertina del proprio film** e una
**trama vera**; nessun titolo porta suffissi di sala; il DB si bonifica al primo seed
successivo al rilascio.

## Decisioni chiuse (non si riaprono)

1. **Poster** — prima il poster della sala (`source_poster`), Wikidata solo dopo e solo
   per completare i buchi. Il `P18` non è una locandina: si accetta solo se il nome file
   Commons parla di poster/locandina.
2. **Trama** — solo dai siti delle sale (pagina film / JSON-LD / primo paragrafo).
   Wikidata non fornisce più `description`: i suoi one-liner («film del 2026 diretto
   da…») non entrano più in `films.json`.
3. **Costo** — circa 55 richieste extra per run (una pagina film per film che ne ha
   bisogno). Nessun `make scrape` durante il ciclo.
4. **Ambito completo** — copertine, trame, HTML/prezzi, titoli «C.A.», durata/regia UCI.

## Fatti verificati (2026-11-30, dataset live 38 film / 8 sale)

- `scraper/scraper/metadata.py:272,281` guarda solo `poster`: i connettori riempiono
  `source_poster`, quindi Wikidata vince e mette il `P18` (foto di Mungiu, «Magnani
  bimba», foto del cast).
- The Space in produzione usa solo CineMap (`cinemap.py:161`), che non porta metadati:
  6 film senza poster, 7 senza trama su Corciano. Le pagine film CineMap hanno JSON-LD
  `Movie` con poster TMDb, trama 200–880 caratteri, regia, durata `PT*`, generi.
- Trame one-liner da Wikidata su Zenith 27/28/29, Castello 28 e «Tic, Toc» 30 senza
  trama; le trame vere stanno nel primo `article p` della pagina film (353–878
  caratteri). Concordia 7/13 hanno trame sbagliate o troppo corte.
- PostModernissimo: `_extract_content` prende il primo `"content"` nella finestra di
  3000 caratteri; per Look Back e Ritorno al tratturo è un prezzo (`$23`).
- UCI: descrizioni con «CONTENUTO ALTERNATIVO» e coda «Si ricorda che il film inizia
  circa 25 minuti…»; titoli con «C.A.»; 9 film senza durata/regia benché la pagina film
  abbia `duration` `PT*` e `director`.
- HTML in trama: `film/1` synopsis inizia con `<p><strong><em>` e
  `app/src/screens/MovieDetailScreen.js:216` lo rende grezzo; il backend tiene la
  sinossi più lunga, quindi la riga HTML vecchia batte quella pulita più corta.
- `scraper/.wikidata_cache.json` non è nel `.dockerignore`: entra nell'immagine e
  riporta in produzione i one-liner già cachati.

## Vincoli

- Nessuna dipendenza nuova; forma dei JSON invariata.
- Niente `make scrape` durante il ciclo (fixture dalle pagine scaricate oggi; la
  produzione rigenera da sola).
- Documentazione aggiornata nello stesso ciclo.
- Non committare `scraper/output/_prod_films_audit.json`.
- Gate: `make lint`, `make test`, `make test-scraper` verdi.

## Criteri di successo

1. Un film The Space esce dal connettore con poster TMDb e trama.
2. Nessun one-liner Wikidata in `films.json`.
3. Nessun `<p>` nel synopsis del DB.
4. «Mustang C.A.» è «Mustang».
5. Gate verdi, docs allineate.

## Esclusioni

- Non si riapre il lock.
- Non si cambia la forma dei JSON né il contratto API.
- Non si aggiungono cinema o dipendenze.
- Non si esegue scraping live completo.
