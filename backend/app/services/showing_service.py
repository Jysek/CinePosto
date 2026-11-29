"""Business logic per Showing (spettacoli).

Qui vive **l'unica** definizione della finestra temporale di default. Prima
`/showings` e `/cinema/{slug}/showings` calcolavano i default ognuno per conto
proprio: due copie della stessa regola significano due verità da tenere
allineate a mano, e una divergenza silenziosa il giorno in cui una delle due
cambia. Il service espone la regola; i router traducono solo gli errori in HTTP.
"""

from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models.showing import Showing
from app.repositories import showing_repo

# Finestra di default: `date_from` + 7 giorni = 8 giorni inclusi. È il valore
# che il vecchio `/cinema/{slug}/showings` usava, quindi il comportamento
# osservabile delle due rotte resta identico.
DEFAULT_WINDOW_DAYS = 7


def resolve_window(date_from: date | None, date_to: date | None) -> tuple[date, date]:
    """Normalizza i due estremi richiesti nei default della finestra.

    `date_to` mancante si ancora a `date_from` (e non a "oggi"): un range che
    parte nel futuro deve coprire 8 giorni da lì, non accorciarsi da solo.
    Un range invertito è un errore di dominio, non un caso da svuotare in
    silenzio: il client ha sbagliato a comporre la query e deve saperlo.
    Resta `ValueError` perché il service non conosce HTTP (il 422 lo decide il router).
    """
    start = date_from or date.today()
    end = date_to or (start + timedelta(days=DEFAULT_WINDOW_DAYS))
    if start > end:
        raise ValueError("date_from non può essere successiva a date_to")
    return start, end


def list_showings(
    db: Session,
    target_date: date | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[Showing]:
    """Spettacoli di tutti i cinema: una data singola, oppure un range.

    `date` vince sul range: è il parametro storico e non deve cambiare
    significato ora che il range esiste. Il range viene comunque validato, così
    una query malformata resta un errore anche quando il suo esito verrebbe
    ignorato. Una sola query con Film e Cinema pre-caricati sostituisce il
    fan-out del client (una richiesta per cinema).
    """
    start, end = resolve_window(date_from, date_to)
    if target_date is not None:
        return showing_repo.list_by_date(db, target_date)
    return showing_repo.list_by_date_range(db, start, end)


def list_cinema_showings(
    db: Session,
    cinema_slug: str,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[Showing]:
    """Programmazione di un singolo cinema nella finestra richiesta.

    Stessi default di `list_showings`: un cinema e tutti i cinema non devono
    rispondere con finestre diverse agli stessi parametri.
    """
    start, end = resolve_window(date_from, date_to)
    return showing_repo.list_by_cinema_in_range(db, cinema_slug, start, end)
