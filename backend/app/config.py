"""Settings centralizzate caricate da .env (pydantic-settings)."""

from functools import lru_cache
import ipaddress
import os
from pathlib import Path

from pydantic import Field, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Default CORS per sviluppo locale (Expo dev server, Metro bundler, web build).
# In produzione vengono sovrascritti da CORS_ORIGINS nel .env.
_DEV_CORS_DEFAULTS = [
    "http://localhost:8081",  # Metro bundler
    "http://localhost:8090",  # Metro, quando la 8081 è occupata (make dev)
    "http://localhost:19006",  # Expo web
    "http://localhost:3000",  # test web occasionale
]

# Limiti delle liste pubbliche. Costanti di modulo (non campi di Settings) perché
# fanno da default nei `Query()` dei router, valutati all'import: un Settings letto
# a runtime non potrebbe popolarli.
# Il default degli showings è tarato sul payload: 500 righe x ~870 B misurate in
# produzione ~= 435 KB, sotto il tetto di 500 KB del brief (B3). Il tetto massimo
# lascia spazio a una città grande senza aprire la porta al dump illimitato.
CINEMAS_DEFAULT_LIMIT = 200
CINEMAS_MAX_LIMIT = 500
SHOWINGS_DEFAULT_LIMIT = 500
SHOWINGS_MAX_LIMIT = 1000


class Settings(BaseSettings):
    """Configurazione dell'applicazione, letta da variabili d'ambiente e file .env.

    Ogni campo ha un default dev-friendly: il backend parte anche senza .env.
    In produzione i valori vanno espliciti (vedi .env.example per il formato:
    CORS_ORIGINS deve essere un array JSON, non CSV — limite di pydantic-settings 2.6).
    """

    # pydantic-settings: legge automaticamente i valori dal file .env
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = "development"
    log_level: str = "INFO"

    # DB: default dev-friendly (SQLite locale). In prod si passa via .env.
    database_url: str = "sqlite:///./cineposto.db"

    # Path del JSON scraper. Relativo alla cartella backend/ di default;
    # viene risolto a path assoluto al load, cosi' non dipende dalla CWD.
    scraper_output_dir: Path = Path("../scraper/output")

    # Archiviazione dei residui del seed (soft delete con `removed_at`): le righe non
    # piu' nei JSON dell'ultima importazione si marcano come fuori programmazione,
    # mai si cancellano (decisione dell'utente: i dati storici si conservano).
    seed_archive_enabled: bool = True
    # Guardia anti-fonte-rotta: se per un cinema gli showings importati sono meno di
    # `seed_archive_min_ratio` di quelli gia' nel DB per la stessa finestra, sembra una
    # fonte andata a metà e non una programmazione cambiata: l'archiviazione si salta.
    seed_archive_min_ratio: float = 0.5

    # Freschezza del dataset: lo scraper gira una volta al giorno (09:00). Oltre
    # questa soglia l'app avverte l'utente che la programmazione può essere vecchia.
    # 36h = due cicli mancati non si perdonano, uno saltato sì.
    dataset_stale_after_hours: int = 36

    # Cache HTTP delle letture pubbliche (brief B7): ETag debole + Cache-Control.
    # 60 s di copia fresca + 300 s di stale-while-revalidate: il client continua a
    # mostrare la copia vecchia mentre rivalida in background, così una run dello
    # scraper non svuota la cache di tutti gli utenti nello stesso istante.
    http_cache_max_age_seconds: int = 60
    http_cache_stale_while_revalidate_seconds: int = 300

    # Rate limit per IP (brief B8): finestra scorrevole in memoria, azzerata al
    # riavvio del processo (accettato dal brief). 120 richieste al minuto stanno
    # sopra il fabbisogno di una home con 20 locandine e 8 giorni di programmazione.
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60

    # Indirizzi dei proxy nostri, in CSV di IP/CIDR. Vuoto = nessuno fidato: la chiave
    # del rate limit resta il peer diretto. Quando il peer e' in elenco la chiave viene
    # da `client_ip_header` se impostato, altrimenti dall'ultimo hop non fidato di
    # `X-Forwarded-For`. In produzione: `172.16.0.0/12`, sia dietro Caddy (rete bridge
    # Docker) sia su Fly (il proxy raggiunge la VM su IPv4 privato, non 6PN).
    trusted_proxies: str = ""

    # Nome dell'header che il proxy di QUESTO deployment imposta e che il client non
    # puo' scegliere (es. `fly-client-ip`). Serve dove l'ultimo hop di
    # `X-Forwarded-For` non e' l'IP del client: su Fly il proxy raggiunge la VM via
    # IPv4 privato e quell'ultimo hop e' l'IP pubblico dell'app. Letto solo se il
    # peer e' fidato; vuoto = scan di `X-Forwarded-For` come prima.
    client_ip_header: str = ""

    # Budget separato del proxy locandine: una pagina con 20 poster non consuma le 120
    # richieste delle API, ma il proxy e' l'unico endpoint che esce in rete e non puo'
    # restare illimitato (era l'amplificatore del riempimento disco).
    poster_rate_limit_requests: int = 60

    # Proxy locandine (brief B9): host extra ammessi oltre a quelli dei
    # `Film.poster_url` del DB, in CSV. Vuoto = solo gli host del DB.
    poster_allowed_hosts: str = ""
    # Timeout dell'intera richiesta al CDN della locandina.
    poster_timeout_seconds: float = 5.0
    # Tetto del corpo scaricato: una locandina reale sta sotto 1 MB, 5 MB lascia
    # margine ai formati moderni senza aprire la porta a download arbitrari.
    poster_max_bytes: int = 5 * 1024 * 1024
    # Tetto della cache su disco: 64 MB su un volume da 1 GB condiviso col DB. Prima
    # di scrivere, se si sfora, si cancellano le locandine piu' vecchie (mtime): il
    # seed notturno non deve trovare il disco pieno di poster.
    poster_cache_max_bytes: int = 64 * 1024 * 1024
    # Cache su disco: se assente si deriva dalla cartella del DB SQLite, così
    # in produzione (DB su /data) finisce sul volume persistente.
    poster_cache_dir: Path | None = None

    # Base pubblica del sito: canonical, og:url, sitemap e robots. Senza dominio
    # proprio il web vive su fly.dev: cambiarla e' una variabile, non un deploy.
    # Lo slash finale si normalizza via (sitemap e canonical compongono `base + path`).
    public_base_url: str = "https://cineposto.fly.dev"

    # Analisi cookieless (piano v1-web-distribuzione, passo 8): vuota = nessuno
    # script iniettato. Con un valore si inietta un solo `<script async src=...>`;
    # il fornitore lo sceglie chi configura, il codice non ne privilegia nessuno.
    # Nessun cookie e nessun identificatore personale: e' un vincolo del brief.
    analytics_src: str = ""

    # CORS: se .env non specifica CORS_ORIGINS, usa i default dev.
    cors_origins: list[str] = Field(default_factory=lambda: list(_DEV_CORS_DEFAULTS))

    # ADMIN TOKEN: nessun default insicuro. In sviluppo, se .env non lo setta, viene
    # generato un token random per il processo; in produzione la sua assenza è un errore.
    admin_token: str = ""

    @property
    def poster_allowed_hosts_set(self) -> set[str]:
        """Host extra del proxy: CSV ripulito, minuscolo, senza voci vuote."""
        return {host.strip().lower() for host in self.poster_allowed_hosts.split(",") if host.strip()}

    @property
    def trusted_proxies_networks(self) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
        """Reti dei proxy fidati lette dal CSV; una voce non valida ferma l'avvio.

        Meglio un errore all'avvio che un limiter che conta tutti gli utenti insieme
        perche' una rete e' scritta male: l'errore nomina la voce colpevole.
        """
        networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
        for raw in self.trusted_proxies.split(","):
            entry = raw.strip()
            if not entry:
                continue
            try:
                networks.append(ipaddress.ip_network(entry, strict=False))
            except ValueError as exc:
                raise ValueError(f"TRUSTED_PROXIES: voce non valida {entry!r}") from exc
        return tuple(networks)

    @property
    def resolved_poster_cache_dir(self) -> Path:
        """Cartella della cache locandine, sempre assoluta.

        Se `poster_cache_dir` è valorizzata vince lei; altrimenti la cache vive
        accanto al DB SQLite. Per `sqlite:////data/cineposto.db` è
        `/data/poster_cache`; per il default relativo `sqlite:///./cineposto.db`
        è `data/poster_cache` sotto la CWD (backend/data, già ignorata da
        .gitignore). Gli altri URL (DB in memoria o non SQLite) usano lo stesso
        `data/poster_cache` relativo alla CWD: nessun path magico altrove.
        """
        if self.poster_cache_dir is not None:
            return self.poster_cache_dir.expanduser().resolve()

        database_path = self._sqlite_database_path()
        if database_path is not None:
            if database_path.is_absolute():
                return (database_path.parent / "poster_cache").resolve()
            return (database_path.parent / "data" / "poster_cache").resolve()
        return (Path("data") / "poster_cache").resolve()

    def _sqlite_database_path(self) -> Path | None:
        """Path del file SQLite ricavato da `database_url`, None se non è un file."""
        prefix = "sqlite:///"
        if not self.database_url.startswith(prefix):
            return None
        raw_path = self.database_url[len(prefix) :]
        # ":memory:" e le varianti URI non hanno una cartella da cui derivare la cache.
        if not raw_path or raw_path == ":memory:" or raw_path.startswith("file:"):
            return None
        return Path(raw_path)

    @field_validator("scraper_output_dir", mode="after")
    @classmethod
    def _resolve_scraper_dir(cls, v: Path) -> Path:
        """Risolve il path a assoluto al load: il seed non dipende dalla CWD di lancio."""
        return v.expanduser().resolve()

    @field_validator("public_base_url", mode="after")
    @classmethod
    def _normalize_public_base_url(cls, v: str) -> str:
        """Toglie lo slash finale e pretende uno schema http(s) esplicito.

        Meglio fermarsi all'avvio che pubblicare canonical e sitemap con un URL
        relativo o con `ftp://`: un motore di ricerca non li accetterebbe e
        l'errore passerebbe inosservato fino alla prima ispezione.
        """
        base = v.strip().rstrip("/")
        if not base.startswith(("http://", "https://")):
            raise ValueError("PUBLIC_BASE_URL deve iniziare con http:// o https://")
        _scheme, separator, host = base.partition("://")
        if not separator or not host:
            raise ValueError("PUBLIC_BASE_URL deve indicare un host, non solo lo schema")
        return base

    @field_validator("analytics_src", mode="after")
    @classmethod
    def _validate_analytics_src(cls, v: str) -> str:
        """Vuota = analisi spenta. Valorizzata = solo https, cosi' il sito non
        carica script in chiaro da una rete non fidata."""
        src = v.strip()
        if not src:
            return ""
        if not src.startswith("https://"):
            raise ValueError("ANALYTICS_SRC deve iniziare con https:// (o restare vuota)")
        return src

    @field_validator("admin_token", mode="after")
    @classmethod
    def _generate_admin_token_if_empty(cls, v: str, info: ValidationInfo) -> str:
        """Garantisce un token admin presente e mai banale, senza mai stamparlo in produzione.

        Sviluppo: se .env non lo imposta (o contiene il placeholder), viene generato un token
        random e stampato **una volta** all'avvio, così gli endpoint admin restano protetti
        anche su un'installazione non configurata.
        Produzione: nessun token a runtime — se manca, il processo non parte. Un segreto
        stampato nei log di produzione è un segreto bruciato (journald, aggregatori, backup).
        """
        if v and v != "change-me-before-deploy":
            return v

        env = str(info.data.get("env") or os.environ.get("ENV") or "development")
        if env == "production":
            raise ValueError(
                "ADMIN_TOKEN è obbligatorio con ENV=production: "
                'genera un token con `python -c "import secrets; print(secrets.token_urlsafe(32))"` '
                "e mettilo in .env"
            )

        import secrets

        generated = secrets.token_urlsafe(32)
        print(
            f"⚠️  ADMIN_TOKEN non configurato in .env — generato al volo:\n"
            f"    {generated}\n"
            f"    (imposta ADMIN_TOKEN=... in .env per averlo stabile)"
        )
        return generated


@lru_cache
def get_settings() -> Settings:
    """Singleton delle Settings: il .env viene letto una volta sola per processo."""
    return Settings()
