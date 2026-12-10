"""Runtime configuration: paths, URLs, API constants, and timezone helpers."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import os
from pathlib import Path
from zoneinfo import ZoneInfo

from scraper.registry import merge_locations, registry_locations

BASE_DIR = Path(__file__).resolve().parent.parent
# SCRAPER_OUTPUT_DIR sposta l'output fuori dall'albero del codice: serve su Fly (volume
# montato in /data) e in qualunque container dove il package sta in site-packages.
# Senza la variabile resta ./output accanto al package, come in sviluppo.
OUTPUT_DIR = Path(os.getenv("SCRAPER_OUTPUT_DIR", BASE_DIR / "output")).expanduser().resolve()
HISTORY_DIR = OUTPUT_DIR / "history"
CACHE_DIR = OUTPUT_DIR / "cache"
# Stato e checkpoint di una run in corso: sono runtime, non un contratto. Si creano
# solo quando serve (mai all'import) e stanno sotto output/.run, già ignorata da git.
RUN_DIR = OUTPUT_DIR / ".run"
MOVIES_JSON = OUTPUT_DIR / "movies.json"
ERRORS_JSON = OUTPUT_DIR / "errors.json"
CINEMAS_JSON = OUTPUT_DIR / "cinemas.json"

# Coordinate approssimate - verificare prima del deploy della mappa
#
# maps_place_url: place URL di Google Maps, raccolte a mano il 2026-09-25 e allineate
# alle pagine ufficiali il 2026-12-03 per le 7 schede riviste; servono per aprire il
# luogo salvato (nome, foto, recensioni) invece del pin di coordinate. Le URL sono
# senza i parametri di sessione (hl/entry/g_ep), che scadono e non vanno salvati.
MANUAL_CINEMA_LOCATIONS: dict[str, dict] = {
    "postmodernissimo": {
        "name": "PostModernissimo",
        # Verificato dal sito ufficiale postmodernissimo.com (2026-07-02)
        "address": "Via del Carmine 4, 06121 Perugia PG",
        "city": "Perugia",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.1129,
        "lon": 12.3933,
        "website": "https://www.postmodernissimo.com",
        "maps_place_url": "https://www.google.com/maps/place/PostModernissimo/@43.112795,12.3933012,17z/data=!3m1!4b1!4m6!3m5!1s0x132ea07e158767a5:0xf07683069b4f710c!8m2!3d43.112795!4d12.3933012!16s%2Fg%2F11bbw_zg66",
    },
    "the-space-corciano": {
        "name": "The Space Cinema Corciano",
        # Verificato dal sito ufficiale thespacecinema.it (2026-07-02)
        "address": "Via Pierluigi Nervi, 06073 Corciano PG",
        "city": "Corciano",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.0990,
        "lon": 12.3144,
        "website": "https://www.thespacecinema.it",
        # Nome su Maps "The Space Cinema Crociano-Perugia": refuso del luogo su Maps,
        # confermato dall'utente (2026-09-25) che è la sala giusta.
        "maps_place_url": "https://www.google.com/maps/place/The+Space+Cinema+Crociano-Perugia/@43.099009,12.314361,17z/data=!3m1!4b1!4m6!3m5!1s0x132ea711b9c24fdb:0xe2c0ffd36eaeceec!8m2!3d43.099009!4d12.314361!16s%2Fg%2F11b7ln0zcy",
    },
    "the-space-terni": {
        "name": "The Space Cinema Terni",
        # Verificato dal sito ufficiale thespacecinema.it (2026-09-19)
        "address": "Viale Donato Bramante, Snc, 05100 Terni TR",
        "city": "Terni",
        "region": "Umbria",
        "province": "Terni",
        "lat": 42.5727,
        "lon": 12.6355,
        "website": "https://www.thespacecinema.it",
        # Scarto di ~150 m dalle coordinate config: confermato dall'utente (2026-09-25),
        # è la sala giusta e lo scarto è irrilevante.
        "maps_place_url": "https://www.google.com/maps/place/The+Space+Cinema+Terni/@42.571487,12.6365495,17z/data=!3m1!4b1!4m6!3m5!1s0x132efb389b90c005:0x85dc3e8bb721393d!8m2!3d42.571487!4d12.6365495!16s%2Fg%2F1ptw0shwr",
    },
    "uci-perugia": {
        "name": "UCI Cinemas Perugia",
        # Indirizzo indicato da Emanuele (2026-07-02). Verificare su Maps.
        "address": "Viale Centova 1D, 06100 Perugia PG",
        "city": "Perugia",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.0965,
        "lon": 12.3554,
        "website": "https://ucicinemas.it",
        "maps_place_url": "https://www.google.com/maps/place/UCI+Cinemas+Perugia/@43.0964489,12.3554245,17z/data=!3m1!4b1!4m6!3m5!1s0x132ea0b98aff92ed:0x3fb73a068f3414bd!8m2!3d43.0964489!4d12.3554245!16s%2Fg%2F1td2q6pc",
    },
    "cinema-zenith": {
        "name": "Cinema Zenith",
        # Verificato dal JSON-LD del sito ufficiale (2026-09-19)
        "address": "Via Benedetto Bonfigli, 5, 06126 Perugia PG",
        "city": "Perugia",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.10421,
        "lon": 12.39403,
        "website": "https://cinemazenith.it",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Zenith/@43.1041966,12.3941355,17z/data=!3m1!4b1!4m6!3m5!1s0x132ea0628a88a375:0xc2531e10ebbcd02b!8m2!3d43.1041966!4d12.3941355!16s%2Fg%2F1tj357f8",
    },
    "nuovo-cinema-castello": {
        "name": "Nuovo Cinema Castello",
        # Verificato dal JSON-LD del sito ufficiale (2026-09-19)
        "address": "Piazza Gioberti, 06012 Città di Castello PG",
        "city": "Città di Castello",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.45808,
        "lon": 12.24147,
        "website": "https://www.nuovocinemacastello.it",
        "maps_place_url": "https://www.google.com/maps/place/Nuovo+Cinema+Castello/@43.4581657,12.241471,17z/data=!3m1!4b1!4m6!3m5!1s0x132c7297beb30feb:0x7a7d23f9e1f320e0!8m2!3d43.4581657!4d12.241471!16s%2Fg%2F11bwqqschp",
    },
    "cinema-teatro-concordia": {
        "name": "Cinema Teatro Concordia",
        # Verificato dal microdata del sito ufficiale (2026-09-19)
        "address": "Largo Carlo Goldoni 9, 06055 Marsciano PG",
        "city": "Marsciano",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 42.90966,
        "lon": 12.33726,
        "website": "https://www.cineconcordia.it",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Concordia/@42.9097025,12.3372287,17z/data=!3m1!4b1!4m6!3m5!1s0x132ebbf2fc48d631:0x9f1d3182932cd9de!8m2!3d42.9097025!4d12.3372287!16s%2Fg%2F1tdv8y0c",
    },
    "cinema-metropolis": {
        "name": "Cinema Metropolis",
        # Verificato dal microdata del sito ufficiale (2026-09-19)
        "address": "Piazza Carlo Marx, 06019 Umbertide PG",
        "city": "Umbertide",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.30572,
        "lon": 12.33572,
        "website": "https://www.cinemametropolis.it",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Metropolis/@43.3057053,12.3360185,17z/data=!3m1!4b1!4m6!3m5!1s0x132c10d0688444b9:0x4c165b5f9f294018!8m2!3d43.3057053!4d12.3360185!16s%2Fg%2F1ptxwc63j",
    },
    # --- Sale della ricognizione del 2026-11-30 ---------------------------------
    # Indirizzi e coordinate dei blocchi sotto arrivano dal `MovieTheater` JSON-LD
    # della scheda CineMap (una GET per sala, 2026-11-30). Le `maps_place_url`
    # conservano la forma `/maps/place/<nome>/@<lat>,<lon>,17z` senza parametri di
    # sessione; il nome e le coordinate sono quelli verificati sul luogo.
    "cinema-esperia": {
        "name": "Cinema Esperia",
        "address": "Via Roma 25, 06083 Bastia Umbra PG",
        "city": "Bastia Umbra",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.067976,
        "lon": 12.551408,
        "website": "https://www.cinemaesperiabastia.it",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Esperia/@43.067976,12.551408,17z",
    },
    "cinema-nido-dell-aquila": {
        "name": "Cinema Nido dell'Aquila",
        "address": "Via Paolo Rolli 12, 06059 Todi PG",
        "city": "Todi",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 42.783265,
        "lon": 12.404545,
        "website": "https://www.cinemanidodellaquila.it",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Nido+dell%27Aquila/@42.783265,12.404545,17z",
    },
    "cinema-melies": {
        "name": "Nuovo Cinema Méliès",
        "address": "Via della Viola 1, 06122 Perugia PG",
        "city": "Perugia",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.111615,
        "lon": 12.392027,
        "website": "https://www.cinegatti.it/sale/cinema-melies/",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+M%C3%A9li%C3%A8s/@43.111615,12.392027,17z",
    },
    "sant-angelo-cinematografo": {
        "name": "Sant'Angelo Cinematografo",
        "address": "Via Lucida 6, 06122 Perugia PG",
        "city": "Perugia",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.117312,
        "lon": 12.388545,
        "website": "https://www.cinegatti.it/sale/cinema-sant-angelo/",
        "maps_place_url": "https://www.google.com/maps/place/Sant%27Angelo+Cinematografo/@43.117312,12.388545,17z",
    },
    "multisala-politeama-clarici": {
        # Nome pubblico dal sito ufficiale cinemaclarici.it (2026-12-03).
        "name": "Multisala Politeama",
        "address": "Via Garibaldi 141, 06034 Foligno PG",
        "city": "Foligno",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 42.9578779,
        "lon": 12.7078703,
        "website": "https://www.cinemaclarici.it",
        "maps_place_url": "https://www.google.com/maps/place/Multisala+Politeama/@42.9578779,12.7078703,17z",
    },
    "multisala-supercinema-clarici": {
        # Nome pubblico dal sito ufficiale cinemaclarici.it (2026-12-03).
        "name": "Multisala Supercinema",
        "address": "Corso Cavour 84, 06034 Foligno PG",
        "city": "Foligno",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 42.9539747,
        "lon": 12.7058513,
        "website": "https://www.cinemaclarici.it",
        "maps_place_url": "https://www.google.com/maps/place/Multisala+Supercinema/@42.9539747,12.7058513,17z",
    },
    "cinema-astra-gubbio": {
        # Nome pubblico dal titolo/Open Graph del sito ufficiale (2026-12-03).
        "name": "Cinema Astra Gubbio",
        "address": "Via Giovanni Ansidei 47/c, 06024 Gubbio PG",
        "city": "Gubbio",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.3517003,
        "lon": 12.5804433,
        "website": "https://www.cinemaastra.com",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Astra+Gubbio/@43.3517003,12.5804433,17z",
    },
    "cinema-caporali": {
        "name": "Nuovo Cinema Caporali",
        "address": "Piazzetta San Domenico 1, 06061 Castiglione del Lago PG",
        "city": "Castiglione del Lago",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.1267154,
        "lon": 12.0526383,
        "website": "https://www.nuovocinemacaporali.it",
        "maps_place_url": "https://www.google.com/maps/place/Nuovo+Cinema+Caporali/@43.1267154,12.0526383,17z",
    },
    "cinema-sala-frau": {
        "name": "Cinema Sala Frau",
        # Indirizzo dal sito ufficiale cinemasalafrau.it (2026-12-03): «Vicolo San
        # Filippo 19, Spoleto (PG)». Coordinate del nodo OSM «Sala Frau» (Nominatim).
        "address": "Vicolo San Filippo 19, 06049 Spoleto PG",
        "city": "Spoleto",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 42.7347318,
        "lon": 12.7368038,
        "website": "https://cinemasalafrau.it",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Sala+Frau/@42.7347318,12.7368038,17z",
    },
    "cinema-sala-pegasus": {
        "name": "Cinéma Sala Pegasus",
        # Indirizzo dal sito ufficiale cinemasalapegasus.it (2026-12-03):
        # «Piazza Bovio, 1 - 06049 Spoleto (PG)». Coordinate del nodo OSM
        # «Sala Pegasus» (Nominatim).
        "address": "Piazza Bovio 1, 06049 Spoleto PG",
        "city": "Spoleto",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 42.7346316,
        "lon": 12.735021,
        "website": "https://cinemasalapegasus.it/",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Sala+Pegasus/@42.7346316,12.735021,17z",
    },
    "cinema-monicelli": {
        "name": "Cinema Mario Monicelli",
        "address": "Via Vittorio Emanuele 22, 05035 Narni TR",
        "city": "Narni",
        "region": "Umbria",
        "province": "Terni",
        "lat": 42.5166715,
        "lon": 12.5158509,
        "website": "https://www.cinemanarni.com",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Mario+Monicelli/@42.5166715,12.5158509,17z",
    },
    "cinema-don-bosco": {
        "name": "Cinema Teatro Don Bosco",
        "address": "Viale Don Bosco 38, 06023 Gualdo Tadino PG",
        "city": "Gualdo Tadino",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.2330523,
        "lon": 12.7842322,
        "website": "https://www.educareallavitabuona.it",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Teatro+Don+Bosco/@43.2330523,12.7842322,17z",
    },
    "multisala-corso": {
        # Nome pubblico dal titolo/h1 del sito ufficiale CineTuscia (2026-12-03).
        "name": "Multisala Corso Orvieto",
        "address": "Via dei Cartari 13, 05018 Orvieto TR",
        "city": "Orvieto",
        "region": "Umbria",
        "province": "Terni",
        "lat": 42.718139,
        "lon": 12.1104056,
        "website": "https://www.cinetusciavillage.it/mco",
        "maps_place_url": "https://www.google.com/maps/place/Multisala+Corso+Orvieto/@42.718139,12.1104056,17z",
    },
    "politeama-lucioli": {
        "name": "Cityplex Politeama Lucioli",
        "address": "Largo Stanislao Falchi 3, 05100 Terni TR",
        "city": "Terni",
        "region": "Umbria",
        "province": "Terni",
        "lat": 42.5607416,
        "lon": 12.6462966,
        "website": "https://www.cinemapoliteamaterni.it",
        "maps_place_url": "https://www.google.com/maps/place/Cityplex+Politeama+Lucioli/@42.5607416,12.6462966,17z",
    },
    "nuovo-cinema-carpine": {
        "name": "Nuovo Cinema Carpine",
        "address": "Piazzale Giacomo Matteotti, 06063 Magione PG",
        "city": "Magione",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.142613,
        "lon": 12.203699,
        "website": "https://www.cinegatti.it/sale/nuovo-cinema-carpine/",
        "maps_place_url": "https://www.google.com/maps/place/Nuovo+Cinema+Carpine/@43.142613,12.203699,17z",
    },
    "cinema-teatro-astra-san-giustino": {
        "name": "Cinema Teatro Astra",
        "address": "Via Citernese 1/B, 06016 San Giustino PG",
        "city": "San Giustino",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.5477097,
        "lon": 12.1774431,
        "website": "https://www.astrazioni.net",
        "maps_place_url": "https://www.google.com/maps/place/Cinema+Teatro+Astra/@43.5477097,12.1774431,17z",
    },
    "cinema-ed-lewis": {
        "name": "Sala Cinema Ed Lewis",
        # Ex Mattatoio di Montone: non è geocodificato, si usano le coordinate del
        # centro storico (Nominatim, 2026-11-30). Il programma esce sui canali
        # social del cinema e sul portale turistico, non su un sito proprio.
        "address": "Ex Mattatoio, 06014 Montone PG",
        "city": "Montone",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.3623727,
        "lon": 12.3264425,
        "website": "https://montonein.it",
        "maps_place_url": "https://www.google.com/maps/place/Montone/@43.3623727,12.3264425,17z",
    },
    "cinema-ridotto-assisi": {
        "name": "Cinema al Ridotto",
        # Ridotto del Teatro Metastasio, gestito dall'associazione sedici:noni.
        # Indirizzo dal JSON-LD della pagina /programmazione/ (2026-12-03); le
        # coordinate del Teatro Metastasio sono state confermate con Nominatim.
        # Il Ridotto non ha una scheda propria, quindi il place URL punta al
        # teatro che lo ospita.
        "address": "Ridotto del Teatro Comunale Metastasio, Piazzetta Verdi, 06081 Assisi PG",
        "city": "Assisi",
        "region": "Umbria",
        "province": "Perugia",
        "lat": 43.071598,
        "lon": 12.6123285,
        "website": "https://www.16noniassisi.it",
        "maps_place_url": "https://www.google.com/maps/place/Teatro+Metastasio+di+Assisi/@43.071598,12.6123285,17z/data=!3m1!4b1!4m6!3m5!1s0x132e9d37b823c211:0x63c4f15dbea1377!8m2!3d43.071598!4d12.6123285!16s%2Fg%2F11b5wmp7ds",
    },
}

# Le 26 sale storiche restano il fallback manuale: i valori verificati a mano
# (indirizzi, coordinate, URL Maps) vincono sempre campo per campo. Il registro
# nazionale riempie solo i campi che qui mancano e, quando conterrà altre sale
# coperte, le aggiungerà in coda senza toccare il dizionario storico.
CINEMA_LOCATIONS = merge_locations(MANUAL_CINEMA_LOCATIONS, registry_locations())

SCRAPER_LOG = BASE_DIR / "scraper.log"
WIKIDATA_CACHE = BASE_DIR / ".wikidata_cache.json"

# CinePosto scraper operates in Italian local time. The server may run in UTC,
# so we always compute "today" in Europe/Rome regardless of the host timezone.
# Configurable via the SCRAPER_TZ env var for future deployment in other regions.
SCRAPER_TZ = ZoneInfo(os.environ.get("SCRAPER_TZ", "Europe/Rome"))

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
HISTORY_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

FILMS_JSON = OUTPUT_DIR / "films.json"
SHOWINGS_JSON = OUTPUT_DIR / "showings.json"

CITY = "Perugia"

THE_SPACE_CINEMA_ID = 1027  # venue ID from the TheSpace API (hardcoded for cinema/corciano)
THE_SPACE_CINEMA_NAME = "The Space Cinema Corciano"
THE_SPACE_CINEMA_SLUG = "the-space-corciano"
THE_SPACE_BASE_URL = "https://www.thespacecinema.it"
THE_SPACE_API_BASE = f"{THE_SPACE_BASE_URL}/api/microservice"
THE_SPACE_AUTH_URL = f"{THE_SPACE_API_BASE}/auth/token"
# I venue id non sono stabili: `/showings/cinemas` è l'elenco corrente e i connettori
# risolvono l'id dal nome, con la costante per cinema come fallback (vedi thespace.py).
THE_SPACE_CINEMAS_URL = f"{THE_SPACE_API_BASE}/showings/cinemas"
THE_SPACE_FILMS_URL_TEMPLATE = f"{THE_SPACE_CINEMAS_URL}/{{cinema_id}}/films"
THE_SPACE_FILM_DETAIL_URL = f"{THE_SPACE_BASE_URL}/film/{{film_slug}}"
THE_SPACE_CINEMA_URL = f"{THE_SPACE_BASE_URL}/cinema/corciano/al-cinema"
# Terni: stesso microservizio di Corciano, venue 1006 (verificato 2026-09-19).
THE_SPACE_TERNI_ID = 1006
THE_SPACE_TERNI_NAME = "The Space Cinema Terni"
THE_SPACE_TERNI_SLUG = "the-space-terni"
THE_SPACE_TERNI_URL = f"{THE_SPACE_BASE_URL}/cinema/terni/al-cinema"
# Ripiego quando l'API ufficiale risponde 403 agli IP datacenter (Cloudflare managed
# challenge): CineMap pubblica le stesse sessioni come schema.org/ScreeningEvent.
# robots.txt: `User-agent: * → Allow: /` (esclusi /api, /_next, /admin, /anteprima, /pianifica).
CINEMAP_BASE_URL = "https://www.cinemap.it"
CINEMAP_CORCIANO_URL = f"{CINEMAP_BASE_URL}/corciano/cinema/thespace-corciano"
CINEMAP_TERNI_URL = f"{CINEMAP_BASE_URL}/terni/cinema/thespace-terni"

UCI_CINEMA_NAME = "UCI Cinemas Perugia"
UCI_CINEMA_SLUG = "uci-perugia"
UCI_BASE_URL = "https://ucicinemas.it"
UCI_CINEMA_URL = f"{UCI_BASE_URL}/cinema/perugia/"
# Undocumented Cloud Run backend — reverse-engineered from XHR traffic. May change on redeployment.
UCI_API_BASE = "https://myuci---uci-backend-production-nfluwp7wga-oc.a.run.app"
# Il teatro è parametrizzato sullo slug dell'API: Perugia è il default e le altre sale
# UCI usano lo stesso endpoint cambiando il segnaposto `{theatre}`. `UCI_PROGRAMMING_URL`
# resta la stringa storica (con `{date}` ancora placeholder) perché `source_canary.py`,
# `canary.py` e `healthcheck.py` la importano e la formattano così com'è.
UCI_THEATRE_API_SLUG = "uci-cinemas-perugia"
UCI_PROGRAMMING_URL_TEMPLATE = f"{UCI_API_BASE}/api/theatres/{{theatre}}/programming/{{date}}"
UCI_PROGRAMMING_URL = UCI_PROGRAMMING_URL_TEMPLATE.format(theatre=UCI_THEATRE_API_SLUG, date="{date}")

POSTMOD_CINEMA_NAME = "PostModernissimo"
POSTMOD_CINEMA_SLUG = "postmodernissimo"
POSTMOD_BASE_URL = "https://www.postmodernissimo.com"
POSTMOD_CINEMA_URL = POSTMOD_BASE_URL

CINEMA_ZENITH_NAME = "Cinema Zenith"
CINEMA_ZENITH_SLUG = "cinema-zenith"
CINEMA_ZENITH_BASE_URL = "https://cinemazenith.it"
CINEMA_ZENITH_URL = f"{CINEMA_ZENITH_BASE_URL}/"
CINEMA_ZENITH_WEEK_URL = f"{CINEMA_ZENITH_BASE_URL}/programmazione-settimana/"

# Il sito senza `www` risponde 301 verso il proxy Aruba: l'host con `www` è
# obbligatorio in ogni richiesta (vedi docs/scraper/connettori/nuovo-cinema-castello.md).
NUOVO_CASTELLO_NAME = "Nuovo Cinema Castello"
NUOVO_CASTELLO_SLUG = "nuovo-cinema-castello"
NUOVO_CASTELLO_BASE_URL = "https://www.nuovocinemacastello.it"
NUOVO_CASTELLO_URL = f"{NUOVO_CASTELLO_BASE_URL}/"

# `www` obbligatorio: senza risponde 301 verso il proxy Aruba (come Castello).
CONCORDIA_NAME = "Cinema Teatro Concordia"
CONCORDIA_SLUG = "cinema-teatro-concordia"
CONCORDIA_BASE_URL = "https://www.cineconcordia.it"
CONCORDIA_URL = f"{CONCORDIA_BASE_URL}/"

# `www` obbligatorio (come Castello/Concordia). La homepage non ha orari: il
# connettore scopre i film correnti da `/` e poi legge `/films/<slug>/`.
METROPOLIS_NAME = "Cinema Metropolis"
METROPOLIS_SLUG = "cinema-metropolis"
METROPOLIS_BASE_URL = "https://www.cinemametropolis.it"
METROPOLIS_URL = f"{METROPOLIS_BASE_URL}/"
# Alternativa a finestra corta (solo oggi); non usata dal connettore a due fasi.
METROPOLIS_TODAY_URL = f"{METROPOLIS_BASE_URL}/oggi-in-sala/"

# --- Sale della ricognizione del 2026-11-30 ---------------------------------
# Microdata schema.org: un solo estrattore (`SchemaOrgExtractor`) copre Esperia,
# Nido dell'Aquila, la famiglia cinegatti e Caporali. L'URL è quello verificato
# il 2026-11-30: alcuni siti di CineMap puntavano a URL ormai `404`.
ESPERIA_NAME = "Cinema Esperia"
ESPERIA_SLUG = "cinema-esperia"
ESPERIA_BASE_URL = "https://www.cinemaesperiabastia.it"
ESPERIA_URL = f"{ESPERIA_BASE_URL}/"

NIDO_NAME = "Cinema Nido dell'Aquila"
NIDO_SLUG = "cinema-nido-dell-aquila"
NIDO_BASE_URL = "https://www.cinemanidodellaquila.it"
NIDO_URL = f"{NIDO_BASE_URL}/"

CINEGATTI_BASE_URL = "https://www.cinegatti.it"
# Ogni sala ha la sua pagina: il connettore è parametrizzato sullo slug della sala.
# Carpine è sulla stessa piattaforma di Méliès e Sant'Angelo: la pagina `/sale/` è
# la fonte ufficiale, CineMap era solo un ripiego nato da una premessa sbagliata.
CINEGATTI_MELIES_URL = f"{CINEGATTI_BASE_URL}/sale/cinema-melies/"
CINEGATTI_SANTANGELO_URL = f"{CINEGATTI_BASE_URL}/sale/cinema-sant-angelo/"
CINEGATTI_CARPINE_URL = f"{CINEGATTI_BASE_URL}/sale/nuovo-cinema-carpine/"
MELIES_NAME = "Nuovo Cinema Méliès"
MELIES_SLUG = "cinema-melies"
SANTANGELO_NAME = "Sant'Angelo Cinematografo"
SANTANGELO_SLUG = "sant-angelo-cinematografo"
CARPINE_NAME = "Nuovo Cinema Carpine"
CARPINE_SLUG = "nuovo-cinema-carpine"

CAPORALI_NAME = "Nuovo Cinema Caporali"
CAPORALI_SLUG = "cinema-caporali"
CAPORALI_BASE_URL = "https://www.nuovocinemacaporali.it"
CAPORALI_URL = f"{CAPORALI_BASE_URL}/"

# --- Sale della ricognizione del 2026-12-01 ---------------------------------
# Cinema al Ridotto (Assisi), gestito dall'associazione sedici:noni. La pagina
# `/programmazione/` espone un JSON-LD `@graph` con `ScreeningEvent` +
# `workPresented` come le sale della famiglia schema.org, quindi il connettore
# riusa lo stesso estrattore. Il sito è WordPress con Yoast: `robots.txt`
# consente la scansione.
RIDOTTO_NAME = "Cinema al Ridotto"
RIDOTTO_SLUG = "cinema-ridotto-assisi"
RIDOTTO_BASE_URL = "https://www.16noniassisi.it"
RIDOTTO_URL = f"{RIDOTTO_BASE_URL}/programmazione/"

# I due Clarici condividono un solo backend PHP: `movies.json` espone la
# programmazione con la chiave di sala (`Politeama` / `Supercinema`).
CLARICI_BASE_URL = "https://www.cinemaclarici.it"
CLARICI_MOVIES_URL = f"{CLARICI_BASE_URL}/backend/movies.json"
CLARICI_POLITEAMA_NAME = "Multisala Politeama Clarici"
CLARICI_POLITEAMA_SLUG = "multisala-politeama-clarici"
CLARICI_SUPERCINEMA_NAME = "Multisala Supercinema Clarici"
CLARICI_SUPERCINEMA_SLUG = "multisala-supercinema-clarici"

ASTRA_GUBBIO_NAME = "Cinema Astra"
ASTRA_GUBBIO_SLUG = "cinema-astra-gubbio"
ASTRA_GUBBIO_BASE_URL = "https://www.cinemaastra.com"
ASTRA_GUBBIO_URL = f"{ASTRA_GUBBIO_BASE_URL}/"
ASTRA_GUBBIO_MOVIES_URL = f"{ASTRA_GUBBIO_BASE_URL}/movies/"

FRAU_NAME = "Cinema Sala Frau"
FRAU_SLUG = "cinema-sala-frau"
# `www` rompe il TLS: il certificato è intestato al solo host senza prefisso.
FRAU_BASE_URL = "https://cinemasalafrau.it"
FRAU_URL = f"{FRAU_BASE_URL}/"
FRAU_PROGRAMMAZIONE_URL = f"{FRAU_BASE_URL}/category/in-programmazione/"

MONICELLI_NAME = "Cinema Mario Monicelli"
MONICELLI_SLUG = "cinema-monicelli"
MONICELLI_BASE_URL = "https://www.cinemanarni.com"
MONICELLI_URL = f"{MONICELLI_BASE_URL}/"

DON_BOSCO_NAME = "Cinema Teatro Don Bosco"
DON_BOSCO_SLUG = "cinema-don-bosco"
DON_BOSCO_BASE_URL = "https://www.educareallavitabuona.it"

MULTISALA_CORSO_NAME = "Multisala Corso"
MULTISALA_CORSO_SLUG = "multisala-corso"
# `ferretticinema.it` è un iframe verso il circuito CineTuscia: la pagina vera è `/mco`.
MULTISALA_CORSO_BASE_URL = "https://www.cinetusciavillage.it"
MULTISALA_CORSO_URL = f"{MULTISALA_CORSO_BASE_URL}/mco"

ASTRA_SAN_GIUSTINO_NAME = "Cinema Teatro Astra"
ASTRA_SAN_GIUSTINO_SLUG = "cinema-teatro-astra-san-giustino"
ASTRA_SAN_GIUSTINO_BASE_URL = "https://www.astrazioni.net"
# Pagina ufficiale corrente della programmazione. Il 2026-12-05 era vuota
# (`view-eventi-astra` presente, 0 `views-row`) su 2 pagine ufficiali su 3; l'archivio
# è fermo al 2025 e la sala è `occasionale`: il connettore resta qui e il canarino
# sorveglia la struttura, senza dati inventati.
ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL = f"{ASTRA_SAN_GIUSTINO_BASE_URL}/programmazione/"

# Pegasus e Lucioli: sito ufficiale leggibile, connettori HTML dedicati.
# Il 2026-12-01 sono state corrette due premesse sbagliate della ricognizione del
# 2026-11-30 (`cinemasalapegasus.wordpress.com` invece di `.it`; dominio con un
# refuso per Lucioli), quindi CineMap non è più la fonte primaria di queste sale.
PEGASUS_BASE_URL = "https://cinemasalapegasus.it"
PEGASUS_URL = f"{PEGASUS_BASE_URL}/"
PEGASUS_NAME = "Cinéma Sala Pegasus"
PEGASUS_SLUG = "cinema-sala-pegasus"
LUCIOLI_BASE_URL = "https://www.cinemapoliteamaterni.it"
LUCIOLI_INDEX_URL = f"{LUCIOLI_BASE_URL}/index.php"
LUCIOLI_NAME = "Cityplex Politeama Lucioli"
LUCIOLI_SLUG = "politeama-lucioli"

# Don Bosco: l'unico sito ufficiale noto (`educareallavitabuona.it`, Google Sites)
# non pubblica gli orari in una forma leggibile — solo eventi e comunicazioni.
# Due omonimi (`cineteatro-donbosco.it` a Marsala e `cineteatrodonbosco.net` a
# Carugate) NON sono questa sala e non vanno interrogati. Fonte: CineMap.
CINEMAP_DON_BOSCO_URL = f"{CINEMAP_BASE_URL}/gualdo-tadino/cinema/don-bosco-gualdo-tadino"

# Ed Lewis non ha un sito proprio e non è su CineMap: la fonte pubblica più
# stabile è l'elenco eventi del Comune di Montone, filtrato per «Ed Lewis»/cinema.
ED_LEWIS_NAME = "Sala Cinema Ed Lewis"
ED_LEWIS_SLUG = "cinema-ed-lewis"
ED_LEWIS_EVENTI_URL = "https://comune.montone.pg.it/eventi"
# La sonda del 2026-12-05 ha mostrato che `?page=2` restituisce eventi diversi dalla
# pagina 1 (0 titoli in comune): la paginazione funziona, quindi il connettore legge
# fino a cinque pagine fermandosi al tetto di trenta eventi.
ED_LEWIS_MAX_PAGES = 5
ED_LEWIS_MAX_EVENTS = 30

# --- Sale di piattaforma verificate dal censimento del 2026-12-09 ------------
# Pagine del tema Creaweb/Webtic: una GET per sala copre la settimana pubblicata.
# Lo slug è quello del registro; la fonte anagrafica resta OSM/MiC (la promozione
# a "covered" vive in `tools/registry_data.PLATFORM_COVERED`).
REGNODELCINEMA_MORETTO_NAME = "Cinema Moretto"
REGNODELCINEMA_MORETTO_SLUG = "cinema-moretto-brescia"
REGNODELCINEMA_MORETTO_URL = "https://www.ilregnodelcinema.com/moretto/"
REGNODELCINEMA_OZ_NAME = "Multisala Oz"
REGNODELCINEMA_OZ_SLUG = "multisala-oz-brescia"
REGNODELCINEMA_OZ_URL = "https://www.ilregnodelcinema.com/multisalaoz/"
NOTORIOUS_CAGLIARI_NAME = "Notorious Cinemas Cagliari"
NOTORIOUS_CAGLIARI_SLUG = "notorious-cinemas-cagliari-cagliari"
NOTORIOUS_CAGLIARI_URL = "https://www.notoriouscinemas.it/cagliari/index.php"
NOTORIOUS_ROVIGO_NAME = "Notorious Cinemas - Rovigo"
NOTORIOUS_ROVIGO_SLUG = "notorious-cinemas-rovigo-rovigo"
NOTORIOUS_ROVIGO_URL = "https://www.notoriouscinemas.it/rovigo/index.php"

REQUEST_TIMEOUT = 30

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
# User-Agent identificabile del progetto (richiesto da AGENTS.md): i nuovi connettori
# lo usano al posto di DEFAULT_USER_AGENT. NON sostituire DEFAULT_USER_AGENT qui:
# i connettori esistenti (postmodernissimo, thespace, uci) si appoggiano a quello Chrome.
PROJECT_USER_AGENT = "CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)"
REQUEST_RETRY = 3
RETRY_BACKOFF = 2
# Etica dello scraping: al massimo una richiesta al secondo per host, condivisa
# tra tutti i connettori che puntano allo stesso dominio (vedi
# `http.HostRateLimiter`). Le soglie stanno qui, non nei singoli connettori.
HOST_RATE_LIMIT_SECONDS = 1.0

CLOAKBROWSER_FINGERPRINT_SEED = int(os.environ.get("CLOAKBROWSER_FINGERPRINT_SEED", "42069"))
CLOAKBROWSER_HEADLESS = os.environ.get("CLOAKBROWSER_HEADLESS", "true").lower() == "true"
CLOAKBROWSER_PAGE_TIMEOUT = 30000  # milliseconds (Playwright timeout unit)

SCHEDULE_INTERVAL_HOURS = 24
REMOVAL_THRESHOLD_DAYS = 7  # days without showings → "rimosso"; 2× this value → permanent purge
SCRAPER_RETRY_DELAY = 300  # seconds before retrying a failed connector (5 min — outlasts most CDN TTLs)

# Il canarino avvisa una fonte sana ma muta solo se dovrebbe pubblicare: le sale
# `settimanale` hanno un palinsesto ricorrente, le `occasionali` no. Quattordici
# giorni coprono due settimane di programmazione, quindi un silenzio oltre la soglia
# è un guasto reale e non la pausa di una sala che proietta a eventi.
SOURCE_SILENCE_DAYS = 14

# Cadenza attesa per sala, chiavi uguali a `CINEMA_LOCATIONS`. Le quattro sale
# occasionali (Astra San Giustino, Ed Lewis, Ridotto Assisi e Sala Frau) restano
# coperte dal controllo strutturale ma non producono falsi allarmi di silenzio.
SOURCE_CADENCE: dict[str, str] = {
    "postmodernissimo": "settimanale",
    "the-space-corciano": "settimanale",
    "the-space-terni": "settimanale",
    "uci-perugia": "settimanale",
    "cinema-zenith": "settimanale",
    "nuovo-cinema-castello": "settimanale",
    "cinema-teatro-concordia": "settimanale",
    "cinema-metropolis": "settimanale",
    "cinema-esperia": "settimanale",
    "cinema-nido-dell-aquila": "settimanale",
    "cinema-melies": "settimanale",
    # Occasionale dal 2026-12-05: tutte le history registrate hanno zero spettacoli e
    # la canaria live l'ha vista muta da 15 giorni con la pagina vuota, ma la sala
    # pubblica a settimane alterne (decisione 7 del brief). Resta `settimanale` chi
    # pubblica ogni settimana.
    "sant-angelo-cinematografo": "occasionale",
    "multisala-politeama-clarici": "settimanale",
    "multisala-supercinema-clarici": "settimanale",
    "cinema-astra-gubbio": "settimanale",
    "cinema-caporali": "settimanale",
    "cinema-sala-frau": "occasionale",
    "cinema-sala-pegasus": "settimanale",
    "cinema-monicelli": "settimanale",
    "cinema-don-bosco": "settimanale",
    "multisala-corso": "settimanale",
    "politeama-lucioli": "settimanale",
    "nuovo-cinema-carpine": "settimanale",
    "cinema-teatro-astra-san-giustino": "occasionale",
    "cinema-ed-lewis": "occasionale",
    "cinema-ridotto-assisi": "occasionale",
    # Piattaforme: le pagine Creaweb pubblicano la settimana intera.
    "cinema-moretto-brescia": "settimanale",
    "multisala-oz-brescia": "settimanale",
    "notorious-cinemas-cagliari-cagliari": "settimanale",
    "notorious-cinemas-rovigo-rovigo": "settimanale",
}

WIKIDATA_ENDPOINT = "https://query.wikidata.org/sparql"
# Wikimedia policy: identifica un endpoint contattabile reale.
WIKIDATA_USER_AGENT = PROJECT_USER_AGENT
WIKIDATA_TIMEOUT = 15

LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_LEVEL = os.environ.get("SCRAPER_LOG_LEVEL", "INFO")


def thespace_films_url(cinema_id: int) -> str:
    """URL delle sessioni di un venue The Space: il cinema è parametrizzato per istanza."""
    return THE_SPACE_FILMS_URL_TEMPLATE.format(cinema_id=cinema_id)


def get_week_dates(ref_date: date | None = None) -> list[str]:
    """Le 8 date ISO da coprire a ogni run: oggi + 7 giorni (finestra di scraping)."""
    d = ref_date or today_local()
    return [(d + timedelta(days=i)).isoformat() for i in range(8)]


def today_local() -> date:
    """Return today's date in the scraper's local timezone.

    Uses `SCRAPER_TZ` (default `Europe/Rome`) so that the scraper rolls over
    to the new "today" at Italian midnight, regardless of the server timezone.
    """
    return datetime.now(SCRAPER_TZ).date()
