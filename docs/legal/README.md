# docs/legal

Questa cartella conserva la copia d'archivio dei testi legali pubblicati nell'app: informativa
sulla privacy, termini d'uso e note legali.

La fonte primaria è `app/src/constants/legal.js`: è da lì che la schermata legale dell'app prende
versione, data e sezioni. I documenti di questa cartella sono una copia fedele di quel testo, con
i valori reali al posto delle interpolazioni. Le due copie devono dichiarare la stessa versione e
la stessa data, e si aggiornano nello stesso commit: se cambia il testo in `legal.js`, si aggiorna
qui il documento corrispondente, altrimenti le due versioni divergono.

| File | Contenuto | Versione dichiarata |
|---|---|---|
| [`privacy-policy.md`](privacy-policy.md) | Informativa sulla privacy, 10 sezioni | 1.0 |
| [`termini.md`](termini.md) | Termini d'uso, 6 sezioni | 1.0 |
| [`note-legali.md`](note-legali.md) | Note legali, 4 sezioni | 1.0 |

Tutti i documenti sono in vigore dall'8 dicembre 2026. Il segnaposto `da-definire` per il
contatto è provvisorio: va sostituito con l'indirizzo reale sia in `legal.js` sia qui, nello stesso
commit.
