"""Re-export degli schemas + risoluzione delle forward reference."""

from .cinema import CinemaOut, CinemaWithCount
from .dataset import DatasetInfo, DatasetSource
from .film import FilmDetail, FilmOut
from .showing import ShowingDetail, ShowingOut, ShowingWithCinema

# FilmDetail contiene `list["ShowingWithCinema"]` come forward reference (stringa).
# Ora che tutti gli schemi sono importati, chiediamo a Pydantic di risolvere
# quel riferimento in classe reale. Senza questa chiamata, /film/{id}
# fallirebbe a runtime con PydanticInvalidForwardRef.
FilmDetail.model_rebuild()

__all__ = [
    "CinemaOut",
    "CinemaWithCount",
    "DatasetInfo",
    "DatasetSource",
    "FilmOut",
    "FilmDetail",
    "ShowingOut",
    "ShowingDetail",
    "ShowingWithCinema",
]
