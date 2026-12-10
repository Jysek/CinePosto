"""SQLAlchemy model: Showing (programmazione: film X cinema Y giorno Z, N orari)."""

from datetime import date as date_type
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.cinema import Cinema
    from app.models.film import Film


class Showing(Base):
    """Programmazione: il film X al cinema Y nel giorno Z, con i suoi orari.

    Classe associativa tra Film e Cinema. Un record per coppia film-cinema-data
    — gli orari multipli del giorno stanno in `times` come stringa JSON, non in
    righe separate. UNIQUE(film_id, cinema_slug, date) rende idempotente il
    re-import notturno. FK con ON DELETE CASCADE: rimosso un film o un cinema,
    spariscono i suoi spettacoli.
    """

    __tablename__ = "showings"
    __table_args__ = (
        UniqueConstraint("film_id", "cinema_slug", "date", name="uq_showing_dedup"),
        Index("ix_showings_date", "date"),
        Index("ix_showings_film", "film_id"),
        Index("ix_showings_cinema", "cinema_slug"),
        Index("ix_showings_date_cinema", "date", "cinema_slug"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    film_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("films.id", ondelete="CASCADE"),
        nullable=False,
    )
    cinema_slug: Mapped[str] = mapped_column(
        String,
        ForeignKey("cinemas.slug", ondelete="CASCADE"),
        nullable=False,
    )
    date: Mapped[date_type] = mapped_column(Date, nullable=False)
    # times = JSON array serializzato, es: '["18:30","21:00"]'
    times: Mapped[str] = mapped_column(String, nullable=False)
    # Forma del titolo pubblicata dalla sala (es. «SHREK - 25MO ANNIVERSARIO»).
    # NULL significa che la sala non ha una forma diversa dal titolo canonico del Film.
    display_title: Mapped[str | None] = mapped_column(String, nullable=True)
    # Forma normalizzata per la ricerca (`normalize_title` del backend), calcolata al seed.
    display_title_normalized: Mapped[str | None] = mapped_column(String, nullable=True)
    language: Mapped[str | None] = mapped_column(String, nullable=True)
    screen: Mapped[str | None] = mapped_column(String, nullable=True)
    buy_url: Mapped[str | None] = mapped_column(String, nullable=True)
    scraped_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    # removed_at = archiviazione, NON cancellazione: valorizzato significa che questo
    # spettacolo non è più nella programmazione importata (ma resta a memoria del passato).
    removed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    film: Mapped["Film"] = relationship(back_populates="showings")
    cinema: Mapped["Cinema"] = relationship(back_populates="showings")
