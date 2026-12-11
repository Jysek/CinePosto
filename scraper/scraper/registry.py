"""Registro delle sale coperte: lettura del file dati e dispatch dei connettori.

`scraper/data/cinemas_master.json` è la fonte di verità su quali sale esistono e
quali sono coperte. Questo modulo la legge e costruisce i connettori solo quando
serve. Non importa `config` né i connettori in testa al file: `config` importa
`registry` per derivare `CINEMA_LOCATIONS`, quindi un import a livello di modulo
chiuderebbe un ciclo. Gli import pesanti stanno dentro `_connector_factories`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from copy import deepcopy
from functools import cache, partial
import json
import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from scraper.connectors.base import BaseConnector

logger = logging.getLogger(__name__)

# Il percorso si calcola da qui, non da `config`: `config` importa questo modulo
# all'avvio, quindi un import inverso sarebbe circolare.
REGISTRY_ENV = "CINEPOSTO_REGISTRY_PATH"
_REGISTRY_RELATIVE_PATH = Path("data") / "cinemas_master.json"


def resolve_registry_path(module_file: str | Path, environ: Mapping[str, str] | None = None) -> Path:
    """Sceglie il file del registro tra i layout in cui lo scraper può girare.

    Ordine:
      1. `CINEPOSTO_REGISTRY_PATH`, se impostata: un override esplicito vince
         sempre, anche se il file non esiste. Meglio un warning che nomina il
         percorso sbagliato che un fallback silenzioso su un altro registro;
      2. `<module>/../../data/cinemas_master.json`: checkout di sviluppo e
         installazione editable (`pip install -e`), dove `__file__` resta sul
         sorgente (nell'immagine: `/opt/scraper-src/scraper/registry.py`);
      3. `<module>/../data/cinemas_master.json`: dati dentro il pacchetto
         installato, per una installazione non editable che li includa.
    Se nessun candidato esiste si restituisce (2): è il percorso che l'errore di
    `_load_cinemas_cached` deve nominare, perché è quello atteso dal progetto.
    """
    module_path = Path(module_file).resolve()
    env = os.environ if environ is None else environ
    override = env.get(REGISTRY_ENV)
    if override:
        return Path(override).expanduser().resolve()
    source_adjacent = module_path.parent.parent / _REGISTRY_RELATIVE_PATH
    installed_package = module_path.parent / _REGISTRY_RELATIVE_PATH
    if source_adjacent.is_file():
        return source_adjacent
    if installed_package.is_file():
        return installed_package
    return source_adjacent


REGISTRY_PATH = resolve_registry_path(__file__)

# Campi dell'anagrafica che il registro può prestare a `CINEMA_LOCATIONS`.
_LOCATION_FIELDS = ("name", "address", "city", "region", "province", "lat", "lon", "website")


class _ConnectorSpec(NamedTuple):
    """Come costruire un connettore per una sala coperta."""

    factory: Callable[[], BaseConnector] | None


@cache
def _load_cinemas_cached(path: Path) -> list[dict]:
    """Legge e valida il registro una volta sola per percorso.

    Restituisce la lista condivisa dalla cache: il chiamante è `load_cinemas`,
    che ne restituisce sempre una copia. Un file assente o malformato non è un
    errore fatale: il registro è un arricchimento, non una dipendenza vitale, e
    l'import di `config` deve restare possibile anche senza il file.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        logger.warning("Registro sale illeggibile (%s): %s", path, exc)
        return []
    if not isinstance(data, dict):
        logger.warning("Registro sale non valido: la radice non è un oggetto (%s)", path)
        return []
    cinemas = data.get("cinemas")
    if not isinstance(cinemas, list):
        logger.warning("Registro sale non valido: manca la lista 'cinemas' (%s)", path)
        return []
    entries = [entry for entry in cinemas if isinstance(entry, dict)]
    if len(entries) != len(cinemas):
        logger.warning(
            "Registro sale: %d voci non oggetto ignorate (%s)",
            len(cinemas) - len(entries),
            path,
        )
    return entries


def load_cinemas(path: Path | None = None) -> list[dict]:
    """Tutte le sale del registro, in ordine di file; [] se il file manca."""
    resolved = Path(path) if path is not None else REGISTRY_PATH
    return deepcopy(_load_cinemas_cached(resolved))


def covered_cinemas(path: Path | None = None) -> list[dict]:
    """Le sole sale con `status == "covered"`, in ordine di file."""
    return [entry for entry in load_cinemas(path) if entry.get("status") == "covered"]


def registry_locations(path: Path | None = None) -> dict[str, dict]:
    """Anagrafica minimale delle sale coperte: slug → campi valorizzati.

    Esclude i campi assenti o vuoti: `merge_locations` deve poterli riempire col
    fallback manuale senza sovrascrivere con un None. L'ordine è quello del file.
    """
    locations: dict[str, dict] = {}
    for entry in covered_cinemas(path):
        slug = entry.get("slug")
        if not slug:
            logger.warning("Sala coperta senza slug nel registro (%s)", path or REGISTRY_PATH)
            continue
        locations[slug] = {
            field: entry[field] for field in _LOCATION_FIELDS if entry.get(field) is not None and entry.get(field) != ""
        }
    return locations


def merge_locations(fallback: dict[str, dict], registry: dict[str, dict]) -> dict[str, dict]:
    """Fonde le anagrafiche con precedenza al fallback manuale.

    Ordine: prima gli slug del fallback nel loro ordine (le 26 sale storiche
    mantengono l'ordine di sempre), poi le sole sale del registro in ordine
    alfabetico. I dizionari restituiti sono copie: nessun input viene mutato.
    Un campo vuoto/None del fallback non cancella il valore del registro.
    """
    merged: dict[str, dict] = {}
    for slug, fallback_info in fallback.items():
        location = deepcopy(registry.get(slug, {}))
        for field, value in fallback_info.items():
            if value is not None and value != "":
                location[field] = deepcopy(value)
            elif field not in location:
                location[field] = deepcopy(value)
        merged[slug] = location
    for slug in sorted(set(registry) - set(fallback)):
        merged[slug] = deepcopy(registry[slug])
    return merged


def _normalize(value: str | None) -> str:
    """Forma confrontabile per regione e catena: minuscolo, senza spazi ai bordi."""
    return (value or "").strip().casefold()


def _connector_factories() -> dict[str, _ConnectorSpec]:
    """Tabella slug → factory/catena, nell'ordine storico di `main.py`.

    Gli import stanno qui dentro e non in testa al modulo: `config` importa
    `registry`, quindi importare `config` o i connettori a livello di modulo
    chiuderebbe il ciclo. La tabella è l'unico posto in cui si dichiara chi è
    coperto: aggiungere una sala significa aggiungere una riga qui, senza
    toccare l'orchestrazione. La catena usata dai filtri è il campo `chain` del
    registro, non una seconda verità scritta qui.
    """
    from scraper.config import (
        CINEGATTI_MELIES_URL,
        CINEGATTI_SANTANGELO_URL,
        CINEMAP_CORCIANO_URL,
        CINEMAP_TERNI_URL,
        CLARICI_POLITEAMA_NAME,
        CLARICI_POLITEAMA_SLUG,
        CLARICI_SUPERCINEMA_NAME,
        CLARICI_SUPERCINEMA_SLUG,
        MELIES_NAME,
        MELIES_SLUG,
        NOTORIOUS_CAGLIARI_NAME,
        NOTORIOUS_CAGLIARI_SLUG,
        NOTORIOUS_CAGLIARI_URL,
        NOTORIOUS_ROVIGO_NAME,
        NOTORIOUS_ROVIGO_SLUG,
        NOTORIOUS_ROVIGO_URL,
        REGNODELCINEMA_MORETTO_NAME,
        REGNODELCINEMA_MORETTO_SLUG,
        REGNODELCINEMA_MORETTO_URL,
        REGNODELCINEMA_OZ_NAME,
        REGNODELCINEMA_OZ_SLUG,
        REGNODELCINEMA_OZ_URL,
        SANTANGELO_NAME,
        SANTANGELO_SLUG,
        THE_SPACE_CINEMA_ID,
        THE_SPACE_CINEMA_NAME,
        THE_SPACE_CINEMA_SLUG,
        THE_SPACE_CINEMA_URL,
        THE_SPACE_TERNI_ID,
        THE_SPACE_TERNI_NAME,
        THE_SPACE_TERNI_SLUG,
        THE_SPACE_TERNI_URL,
    )
    from scraper.connectors.cinegatti import CineGattiConnector
    from scraper.connectors.cinema_astra_gubbio import CinemaAstraGubbioConnector
    from scraper.connectors.cinema_astra_san_giustino import CinemaAstraSanGiustinoConnector
    from scraper.connectors.cinema_caporali import NuovoCinemaCaporaliConnector
    from scraper.connectors.cinema_don_bosco import CinemaDonBoscoConnector
    from scraper.connectors.cinema_ed_lewis import CinemaEdLewisConnector
    from scraper.connectors.cinema_esperia import CinemaEsperiaConnector
    from scraper.connectors.cinema_metropolis import CinemaMetropolisConnector
    from scraper.connectors.cinema_monicelli import CinemaMonicelliConnector
    from scraper.connectors.cinema_multisala_corso import MultisalaCorsoConnector
    from scraper.connectors.cinema_nido_dell_aquila import CinemaNidoDellAquilaConnector
    from scraper.connectors.cinema_nuovo_carpine import NuovoCinemaCarpineConnector
    from scraper.connectors.cinema_politeama_lucioli import PoliteamaLucioliConnector
    from scraper.connectors.cinema_ridotto_assisi import CinemaRidottoAssisiConnector
    from scraper.connectors.cinema_sala_frau import CinemaSalaFrauConnector
    from scraper.connectors.cinema_sala_pegasus import CinemaSalaPegasusConnector
    from scraper.connectors.cinema_teatro_concordia import CinemaTeatroConcordiaConnector
    from scraper.connectors.cinema_zenith import CinemaZenithConnector
    from scraper.connectors.clarici import ClariciConnector
    from scraper.connectors.nuovo_cinema_castello import NuovoCinemaCastelloConnector
    from scraper.connectors.platform_notorious import NotoriousCinemasConnector
    from scraper.connectors.platform_regnodelcinema import RegnoDelCinemaConnector
    from scraper.connectors.postmodernissimo import PostModernissimoConnector
    from scraper.connectors.thespace import TheSpaceConnector
    from scraper.connectors.uci import UCIConnector

    return {
        "postmodernissimo": _ConnectorSpec(PostModernissimoConnector),
        "the-space-corciano": _ConnectorSpec(
            partial(
                TheSpaceConnector,
                THE_SPACE_CINEMA_ID,
                THE_SPACE_CINEMA_NAME,
                THE_SPACE_CINEMA_SLUG,
                THE_SPACE_CINEMA_URL,
                CINEMAP_CORCIANO_URL,
            ),
        ),
        "the-space-terni": _ConnectorSpec(
            partial(
                TheSpaceConnector,
                THE_SPACE_TERNI_ID,
                THE_SPACE_TERNI_NAME,
                THE_SPACE_TERNI_SLUG,
                THE_SPACE_TERNI_URL,
                CINEMAP_TERNI_URL,
            ),
        ),
        "uci-perugia": _ConnectorSpec(UCIConnector),
        "cinema-zenith": _ConnectorSpec(CinemaZenithConnector),
        "nuovo-cinema-castello": _ConnectorSpec(NuovoCinemaCastelloConnector),
        "cinema-teatro-concordia": _ConnectorSpec(CinemaTeatroConcordiaConnector),
        "cinema-metropolis": _ConnectorSpec(CinemaMetropolisConnector),
        "cinema-esperia": _ConnectorSpec(CinemaEsperiaConnector),
        "cinema-nido-dell-aquila": _ConnectorSpec(CinemaNidoDellAquilaConnector),
        "cinema-melies": _ConnectorSpec(partial(CineGattiConnector, MELIES_NAME, MELIES_SLUG, CINEGATTI_MELIES_URL)),
        "sant-angelo-cinematografo": _ConnectorSpec(
            partial(CineGattiConnector, SANTANGELO_NAME, SANTANGELO_SLUG, CINEGATTI_SANTANGELO_URL)
        ),
        "nuovo-cinema-carpine": _ConnectorSpec(NuovoCinemaCarpineConnector),
        "cinema-caporali": _ConnectorSpec(NuovoCinemaCaporaliConnector),
        "multisala-politeama-clarici": _ConnectorSpec(
            partial(
                ClariciConnector,
                "Politeama",
                CLARICI_POLITEAMA_NAME,
                CLARICI_POLITEAMA_SLUG,
                label="CLARICI POLITEAMA",
            )
        ),
        "multisala-supercinema-clarici": _ConnectorSpec(
            partial(
                ClariciConnector,
                "Supercinema",
                CLARICI_SUPERCINEMA_NAME,
                CLARICI_SUPERCINEMA_SLUG,
                label="CLARICI SUPERCINEMA",
            )
        ),
        "cinema-astra-gubbio": _ConnectorSpec(CinemaAstraGubbioConnector),
        "cinema-sala-frau": _ConnectorSpec(CinemaSalaFrauConnector),
        "cinema-monicelli": _ConnectorSpec(CinemaMonicelliConnector),
        "multisala-corso": _ConnectorSpec(MultisalaCorsoConnector),
        "cinema-teatro-astra-san-giustino": _ConnectorSpec(CinemaAstraSanGiustinoConnector),
        "cinema-ed-lewis": _ConnectorSpec(CinemaEdLewisConnector),
        "cinema-sala-pegasus": _ConnectorSpec(CinemaSalaPegasusConnector),
        "politeama-lucioli": _ConnectorSpec(PoliteamaLucioliConnector),
        "cinema-ridotto-assisi": _ConnectorSpec(CinemaRidottoAssisiConnector),
        "cinema-don-bosco": _ConnectorSpec(CinemaDonBoscoConnector),
        # Sale di piattaforma verificate dal censimento del 2026-12-09: il
        # connettore condiviso riceve nome, slug e pagina della sala.
        "cinema-moretto-brescia": _ConnectorSpec(
            partial(
                RegnoDelCinemaConnector,
                REGNODELCINEMA_MORETTO_NAME,
                REGNODELCINEMA_MORETTO_SLUG,
                REGNODELCINEMA_MORETTO_URL,
            )
        ),
        "multisala-oz-brescia": _ConnectorSpec(
            partial(
                RegnoDelCinemaConnector,
                REGNODELCINEMA_OZ_NAME,
                REGNODELCINEMA_OZ_SLUG,
                REGNODELCINEMA_OZ_URL,
            )
        ),
        "notorious-cinemas-cagliari-cagliari": _ConnectorSpec(
            partial(
                NotoriousCinemasConnector,
                NOTORIOUS_CAGLIARI_NAME,
                NOTORIOUS_CAGLIARI_SLUG,
                NOTORIOUS_CAGLIARI_URL,
            )
        ),
        "notorious-cinemas-rovigo-rovigo": _ConnectorSpec(
            partial(
                NotoriousCinemasConnector,
                NOTORIOUS_ROVIGO_NAME,
                NOTORIOUS_ROVIGO_SLUG,
                NOTORIOUS_ROVIGO_URL,
            )
        ),
    }


def connectors_for(
    region: str | None = None,
    chain: str | None = None,
    path: Path | None = None,
) -> list[BaseConnector]:
    """Istanzia i connettori delle sale coperte, filtrati per regione e catena.

    L'ordine è quello storico di `main.py` (la tabella `_connector_factories`).
    Regione e catena sono in AND; il confronto è case-insensitive e la catena
    usa il contenimento ("UCI" trova "UCI Cinemas"). Una sala coperta selezionata
    che non ha una factory è un errore di configurazione: meglio un ValueError
    rumoroso che una sala sparita in silenzio dalla run.
    """
    region_filter = _normalize(region)
    chain_filter = _normalize(chain)
    factories = _connector_factories()
    covered = {entry["slug"]: entry for entry in covered_cinemas(path) if entry.get("slug")}

    selected: list[BaseConnector] = []
    missing: list[str] = []
    for slug, spec in factories.items():
        entry = covered.get(slug)
        if entry is None:
            continue
        if region_filter and _normalize(entry.get("region")) != region_filter:
            continue
        if chain_filter and chain_filter not in _normalize(entry.get("chain")):
            continue
        if spec.factory is None:
            missing.append(slug)
            continue
        selected.append(spec.factory())

    for slug, entry in covered.items():
        if slug in factories:
            continue
        if region_filter and _normalize(entry.get("region")) != region_filter:
            continue
        if chain_filter and chain_filter not in _normalize(entry.get("chain")):
            continue
        missing.append(slug)

    if missing:
        raise ValueError("Sale coperte senza connettore: " + ", ".join(sorted(missing)))
    return selected
