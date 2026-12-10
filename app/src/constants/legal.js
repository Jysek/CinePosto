// Testi legali dell'app come dati strutturati: privacy, termini, note legali.
// Vivono nel codice perché la schermata li rende direttamente, così versione,
// data e sezioni hanno una sola fonte. La copia d'archivio in docs/legal/ deve
// dichiarare la stessa versione e la stessa data: se cambia un testo qui, si
// aggiornano entrambi nello stesso commit, altrimenti le due copie divergono.
//
// I testi citano solo servizi che esistono oggi nell'architettura (hosting,
// repository, mappe). L'analisi è implementata ma spenta: nessun fornitore
// scelto, nessuno script caricato, nessun cookie. Si attiverà solo quando il
// backend inietterà un `ANALYTICS_SRC` valorizzato, e il fornitore sarà
// indicato qui prima dell'attivazione.
// EMAIL_CONTATTO è l'indirizzo pubblico fornito dall'utente, una casella dedicata
// al progetto; va usato sempre tramite interpolazione, mai riscritto a mano nelle
// stringhe, così i testi e la copia d'archivio restano allineati.

// Versione delle sezioni: si incrementa quando cambia il testo.
export const PRIVACY_VERSION = '1.2';
export const TERMS_VERSION = '1.0';

// Data di entrata in vigore, in formato ISO per ordinarla e mostrarla.
export const LEGAL_LAST_UPDATED = '2026-12-10';

// Titolare del trattamento: persona fisica, non una società. La città è quella
// dichiarata dall'utente e serve a identificare la persona senza ambiguità.
export const TITOLARE = 'Andrea Cestelli';
export const TITOLARE_CITTA = 'Sansepolcro (AR)';

// Casella gratuita dedicata al progetto: è il canale dei diritti GDPR e delle
// richieste di rimozione delle sale, quindi deve restare attiva e letta.
export const EMAIL_CONTATTO = 'cineposto@protonmail.com';

export const PRIVACY_SECTIONS = [
  {
    id: 'titolare',
    title: `Titolare del trattamento e contatti`,
    paragraphs: [
      `Il titolare del trattamento dei dati personali è ${TITOLARE} (${TITOLARE_CITTA}), persona fisica, che gestisce CinePosto come progetto personale e non commerciale.`,
      `Per qualsiasi domanda sui dati, per esercitare i diritti descritti più avanti o per chiedere chiarimenti su questo testo si scrive a ${EMAIL_CONTATTO}.`,
      `CinePosto non ha account utente, non richiede registrazione e non chiede dati anagrafici: il servizio si usa in forma anonima.`,
    ],
  },
  {
    id: 'dati',
    title: `Quali dati trattiamo`,
    paragraphs: [
      `Log tecnici del server: quando il browser o l'app chiamano l'API vengono registrati automaticamente indirizzo IP, user agent, data e ora della richiesta e l'indirizzo richiesto. Servono a far funzionare il servizio e a riconoscere gli abusi.`,
      `Posizione: al primo avvio, se non hai ancora scelto una città, l'app chiede l'accesso alla posizione per proporti la città più vicina; lo stesso avviene quando tocchi «Usa la mia posizione». Se l'accesso è concesso, l'app legge le coordinate del dispositivo. Le coordinate servono soltanto a scegliere la città più vicina tra quelle del catalogo, restano sul dispositivo e non vengono salvate né inviate al server. Se neghi il permesso, scegli la città a mano e il servizio funziona allo stesso modo.`,
      `Città e preferiti: la città o la regione che scegli e i cinema che aggiungi ai preferiti restano nella memoria locale del dispositivo (lo storage dell'app; sul web è il localStorage del browser). I preferiti non vengono inviati a CinePosto né condivisi con terzi; si cancellano eliminando i dati dell'app o del sito.`,
      `All'API viene inviato soltanto il nome della città o della regione scelta, come filtro della programmazione: nessuna coordinata e nessun identificativo del dispositivo.`,
      `Dati di programmazione: titoli, orari, sale, locandine e sinossi sono informazioni pubbliche raccolte dai siti dei cinema. Non riguardano te come persona.`,
    ],
  },
  {
    id: 'basi-giuridiche',
    title: `Basi giuridiche`,
    paragraphs: [
      `Log tecnici e sicurezza: la base giuridica è l'interesse legittimo del titolare a mantenere il servizio funzionante e a difenderlo da abusi e attacchi (art. 6, par. 1, lett. f del GDPR).`,
    ],
  },
  {
    id: 'destinatari',
    title: `Destinatari e fornitori`,
    paragraphs: [
      `CinePosto non vende, non cede e non condivide dati personali con terzi per finalità commerciali. I servizi coinvolti oggi sono soltanto questi.`,
      `Fly.io: ospita il backend e lo scraper, quindi tratta i log tecnici delle richieste come fornitore di hosting.`,
      `GitHub: ospita il repository del codice e la pipeline di integrazione continua. Il codice e la documentazione sono pubblici; i log delle esecuzioni non contengono dati degli utenti.`,
      `OpenFreeMap, MapLibre e OpenStreetMap: forniscono la mappa dei cinema. Quando apri la mappa, il browser richiede direttamente a OpenFreeMap i riquadri della mappa, quindi il fornitore vede il tuo indirizzo IP come qualunque server web che visiti. Il codice della mappa (MapLibre GL JS) viene scaricato dal CDN unpkg.com, che riceve anch'esso il tuo indirizzo IP.`,
      `Locandine: le immagini dei film sono caricate direttamente dal dispositivo dagli indirizzi originali pubblicati dalle sale e dai cataloghi (per esempio image.tmdb.org, storage.googleapis.com e i siti delle singole sale). Quegli host ricevono la richiesta dell'immagine, quindi il tuo indirizzo IP, e applicano le proprie informative.`,
      `Link esterni: se tocchi il collegamento a Google Maps o al sito di una sala, esci da CinePosto e si applicano le informative di quei siti. Il passaggio avviene solo per tua scelta.`,
    ],
  },
  {
    id: 'trasferimenti',
    title: `Trasferimenti fuori dall'Unione europea`,
    paragraphs: [
      `I fornitori elencati sopra (Fly.io, GitHub, OpenFreeMap, unpkg.com e gli host delle locandine) sono società internazionali e possono trattare dati anche al di fuori dell'Unione europea, per esempio negli Stati Uniti.`,
      `In questi casi il trasferimento avviene sulla base delle garanzie offerte dai fornitori stessi, come le clausole contrattuali standard approvate dalla Commissione europea o clausole equivalenti previste dai loro termini di servizio.`,
      `Nessun dato personale raccolto da CinePosto viene venduto, affittato o ceduto a terzi, dentro o fuori dall'Unione europea.`,
    ],
  },
  {
    id: 'conservazione',
    title: `Per quanto tempo conserviamo i dati`,
    paragraphs: [
      `Log tecnici del server: non più di 7 giorni, secondo la retention della piattaforma di hosting (Fly.io), che li cancella automaticamente. Non esiste un archivio storico delle richieste.`,
      `Dati di programmazione: non hanno una scadenza di cancellazione, perché sono informazioni pubbliche sugli orari dei cinema e non riguardano persone.`,
    ],
  },
  {
    id: 'diritti',
    title: `I tuoi diritti`,
    paragraphs: [
      `Puoi chiedere in ogni momento l'accesso ai tuoi dati personali, la rettifica se sono inesatti, la cancellazione, la limitazione del trattamento, l'opposizione al trattamento e la portabilità dei dati che hai fornito.`,
      `Per esercitarli scrivi a ${EMAIL_CONTATTO}: il titolare risponde entro un mese, salvo proroga motivata.`,
      `Se ritieni che il trattamento violi la normativa, puoi proporre reclamo al Garante per la protezione dei dati personali (www.garanteprivacy.it), oppure rivolgerti all'autorità di controllo del tuo Paese di residenza.`,
      `Poiché i dati personali trattati sono pochissimi, nella pratica la richiesta più frequente riguarda i log tecnici, che la piattaforma di hosting conserva per non più di 7 giorni.`,
    ],
  },
  {
    id: 'profilazione',
    title: `Nessuna profilazione`,
    paragraphs: [
      `CinePosto non profila gli utenti, non costruisce profili commerciali e non prende decisioni automatizzate che producano effetti giuridici o incidano in modo significativo sulla persona.`,
      `Non ci sono tracker pubblicitari, non ci sono inserzioni e nessun dato viene venduto o scambiato con intermediari.`,
      `Oggi CinePosto non attiva alcuna misura di analisi, non carica script di tracciamento e non usa cookie. Se in futuro venisse attivata, sarebbe una misura aggregata e senza cookie, senza identificatori personali e senza profilazione; il fornitore sarebbe indicato in questa informativa prima dell'attivazione.`,
    ],
  },
  {
    id: 'minori',
    title: `Minori`,
    paragraphs: [
      `Il servizio non è rivolto a minori di 14 anni e non raccoglie consapevolmente dati che li riguardino.`,
      `Se un genitore o un tutore ritiene che un minore abbia comunque trasmesso dati personali, può scrivere a ${EMAIL_CONTATTO}: la richiesta viene gestita e i dati eventualmente presenti vengono cancellati.`,
    ],
  },
  {
    id: 'versione',
    title: `Versione ed entrata in vigore`,
    paragraphs: [
      `Questa informativa è in vigore dal ${LEGAL_LAST_UPDATED} ed è la versione ${PRIVACY_VERSION}.`,
      `Se il testo cambia in modo sostanziale, la versione e la data vengono aggiornate e la nuova versione diventa visibile nella schermata legale dell'app, con l'indicazione della data di entrata in vigore. Continuando a usare il servizio dopo l'aggiornamento prendi visione della nuova versione.`,
      `La stessa versione e la stessa data sono riportate nella copia d'archivio del documento, così le due copie restano allineate.`,
    ],
  },
];

export const TERMS_SECTIONS = [
  {
    id: 'servizio',
    title: `Che cos'è CinePosto`,
    paragraphs: [
      `CinePosto è un aggregatore che mostra in un unico posto la programmazione dei cinema dell'Umbria: film, orari, sale e informazioni pubbliche raccolte dai siti dei cinema.`,
      `CinePosto non è un venditore di biglietti, non gestisce prenotazioni, non incassa pagamenti e non ha alcun rapporto contrattuale con le sale: è uno strumento informativo indipendente.`,
      `L'uso del servizio è gratuito e non richiede registrazione.`,
    ],
  },
  {
    id: 'fonte-e-natura-dei-dati',
    title: `Fonte dei dati e natura indicativa`,
    paragraphs: [
      `Gli orari provengono dai siti ufficiali dei cinema e vengono aggiornati periodicamente in modo automatico. Non esiste una garanzia di completezza, di tempestività o di assenza di errori.`,
      `La programmazione può cambiare, essere sospesa o annullata dalla sala senza preavviso. Prima di organizzarti, verifica sempre l'orario direttamente con il cinema o sul suo sito ufficiale.`,
      `CinePosto non risponde di spostamenti, cancellazioni o informazioni difformi rispetto a quanto pubblicato dalla sala.`,
    ],
  },
  {
    id: 'marchi',
    title: `Marchi e locandine`,
    paragraphs: [
      `I nomi dei cinema, i marchi, le locandine e le immagini promozionali appartengono ai rispettivi titolari e sono usati solo a scopo informativo, per identificare il film e la sala.`,
      `CinePosto non è affiliato, sponsorizzato o approvato dalle sale cinematografiche, dalle case di distribuzione o dai titolari dei marchi.`,
      `Le immagini non vengono ridistribuite come materiale autonomo: restano linkate alla fonte originale o usate per illustrare la programmazione.`,
    ],
  },
  {
    id: 'uso-consentito',
    title: `Uso consentito`,
    paragraphs: [
      `Puoi consultare CinePosto per uso personale e non commerciale e condividerne i link.`,
      `Non è consentito estrarre in modo automatizzato i dati del sito (scraping, crawling massivo, download sistematico), né rivendere, ripubblicare o usare commercialmente i dati raccolti, né interferire con il funzionamento del servizio o tentare di aggirarne i limiti.`,
      `Un uso che danneggi il servizio o le fonti può comportare il blocco tecnico dell'accesso.`,
    ],
  },
  {
    id: 'responsabilita',
    title: `Limitazione di responsabilità`,
    paragraphs: [
      `Il servizio è fornito così com'è, senza garanzie di disponibilità continua, di assenza di errori o di idoneità a uno scopo particolare.`,
      `Nei limiti consentiti dalla legge, il titolare non risponde di danni indiretti o consequenziali derivanti dall'uso o dall'impossibilità di usare il servizio, né dell'affidamento su orari e informazioni raccolte da fonti esterne.`,
      `Nulla in questi termini esclude o limita i diritti che la legge riconosce ai consumatori in modo inderogabile.`,
    ],
  },
  {
    id: 'legge-e-foro',
    title: `Legge applicabile e foro competente`,
    paragraphs: [
      `Questi termini sono regolati dalla legge italiana.`,
      `Per le controversie è competente il foro italiano secondo le regole ordinarie. Se l'utente è un consumatore, resta fermo il foro inderogabile del luogo in cui risiede o ha il domicilio.`,
      `Se una clausola risultasse invalida, le altre restano efficaci.`,
    ],
  },
];

export const LEGAL_NOTES_SECTIONS = [
  {
    id: 'titolare-e-contatto',
    title: `Titolare e contatto`,
    paragraphs: [
      `CinePosto è un progetto personale di ${TITOLARE} (${TITOLARE_CITTA}), non una società e non un servizio commerciale.`,
      `Per segnalazioni, richieste sui dati o comunicazioni sulle sale si scrive a ${EMAIL_CONTATTO}.`,
    ],
  },
  {
    id: 'rimozione',
    title: `Rimozione di una sala`,
    paragraphs: [
      `Se gestisci una sala cinematografica e non vuoi comparire su CinePosto, è sufficiente una richiesta: scrivi a ${EMAIL_CONTATTO} indicando la sala.`,
      `La rimozione avviene entro 7 giorni lavorativi dalla richiesta. Non è richiesta alcuna giustificazione e non ci sono costi.`,
      `La richiesta viene rispettata anche per singoli contenuti, come una locandina o una sinossi: basta dirlo nel messaggio.`,
    ],
  },
  {
    id: 'crediti',
    title: `Crediti`,
    paragraphs: [
      `Il codice di CinePosto è sviluppato da Andrea Cestelli ed è rilasciato con licenza MIT: si può riusare citando la licenza e l'autore originale.`,
      `I dati di programmazione, le locandine e le immagini appartengono alle rispettive sale e ai titolari dei diritti. I vincoli etici della raccolta sono dichiarati nel file NOTICE del repository: la raccolta rispetta robots.txt, ha un rate limit e uno user agent identificabile.`,
      `La documentazione tecnica del progetto è pubblica nello stesso repository.`,
    ],
  },
  {
    id: 'librerie',
    title: `Librerie di terze parti`,
    paragraphs: [
      `Mappe: MapLibre GL JS (licenza BSD) e i riquadri di OpenFreeMap, con i dati di OpenStreetMap (Open Database License, con attribuzione agli autori OSM). L'attribuzione resta visibile sulla mappa.`,
      `App: React Native ed Expo, con le rispettive licenze open source dei progetti.`,
      `Backend: FastAPI, con le rispettive licenze open source dei progetti.`,
      `Le licenze di ciascuna libreria sono quelle dichiarate dai progetti originali: CinePosto non le modifica e non ne concede versioni alternative.`,
    ],
  },
];
