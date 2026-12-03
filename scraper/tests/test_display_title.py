"""Titolo per sala: `Showing.display_title` vive sullo spettacolo, non sulla scheda film.

Il film resta canonico (`Film.title`); ogni showing porta la forma pubblicata
dalla sua sala, stampata alla fusione. La serializzazione emette il campo solo
se differisce dal canonico, aggregando le forme di una riga con «la più
frequente, a pari merito la prima».
"""

from __future__ import annotations

from scraper.delta import _dict_to_film
import scraper.main as main_module
from scraper.main import _deduplicate_films
from scraper.models import Film, Showing, film_to_dict, showings_to_json
from scraper.normalizer import normalize_title


def _film(title: str, cinema: str, *, showing_title: str | None = None, wikidata_id: str | None = None) -> Film:
    """Un film con un solo showing alle 18:00 della sala indicata."""
    return Film(
        title=title,
        title_normalized=normalize_title(title),
        wikidata_id=wikidata_id,
        present_in=[
            Showing(
                cinema=cinema,
                cinema_slug=cinema.lower().replace(" ", "-"),
                date="2026-12-04",
                times=["18:00"],
                display_title=showing_title,
            )
        ],
    )


def test_fusion_stamps_each_showing_with_the_form_of_its_sala():
    """Dopo la fusione ogni showing conserva la forma del cinema che l'ha pubblicata."""
    space = _film("CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO", "The Space")
    breve = _film("Cars - Motori Ruggenti", "UCI")

    fused = _deduplicate_films([space, breve])

    assert len(fused) == 1
    forms = {s.cinema_slug: s.display_title for s in fused[0].present_in}
    assert forms == {
        "the-space": "CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO",
        "uci": "Cars - Motori Ruggenti",
    }
    # il titolo canonico della scheda è la forma dell'alias, non quella di una sala
    assert fused[0].title == "Cars – 20esimo anniversario"


def test_fusion_does_not_overwrite_the_raw_room_form():
    """Il grezzo «C.A.» messo dal connettore UCI non viene sovrascritto dalla fusione."""
    uci = _film("Mustang", "UCI", showing_title="Mustang C.A.")
    space = _film("MUSTANG", "The Space")

    fused = _deduplicate_films([uci, space])

    assert len(fused) == 1
    forms = {s.cinema_slug: s.display_title for s in fused[0].present_in}
    assert forms["uci"] == "Mustang C.A."
    assert forms["the-space"] == "MUSTANG"


def test_consolidated_row_picks_the_most_frequent_room_form():
    """Più forme nello stesso raggruppamento: vince la più frequente."""
    film = Film(
        title="Shrek",
        title_normalized="Shrek",
        present_in=[
            Showing(cinema="Sala", cinema_slug="sala", date="2026-12-04", times=["18:00"], display_title="SHREK"),
            Showing(
                cinema="Sala",
                cinema_slug="sala",
                date="2026-12-04",
                times=["19:00"],
                display_title="SHREK - 25MO ANNIVERSARIO",
            ),
            Showing(cinema="Sala", cinema_slug="sala", date="2026-12-04", times=["20:00"], display_title="SHREK"),
        ],
    )

    rows = film_to_dict(film)["present_in"]

    assert len(rows) == 1
    assert rows[0]["display_title"] == "SHREK"


def test_consolidated_row_tie_keeps_the_first_room_form():
    """A pari merito resta la prima forma incontrata."""
    film = Film(
        title="Shrek",
        title_normalized="Shrek",
        present_in=[
            Showing(cinema="Sala", cinema_slug="sala", date="2026-12-04", times=["18:00"], display_title="SHREK"),
            Showing(
                cinema="Sala",
                cinema_slug="sala",
                date="2026-12-04",
                times=["19:00"],
                display_title="SHREK - 25MO ANNIVERSARIO",
            ),
        ],
    )

    assert film_to_dict(film)["present_in"][0]["display_title"] == "SHREK"


def test_json_omits_display_title_when_it_matches_the_canonical():
    """La forma uguale al canonico non viene emessa né in movies.json né in showings.json."""
    film = _film("Dune", "UCI", showing_title="Dune")

    movies_row = film_to_dict(film)["present_in"][0]
    showings_row = showings_to_json([film], "2026-12-04", "2026-12-11")["showings"][0]

    assert "display_title" not in movies_row
    assert "display_title" not in showings_row


def test_json_keeps_display_title_when_it_differs_from_the_canonical():
    """La forma della sala diversa dal canonico finisce in entrambi i JSON."""
    film = _film("Dune", "UCI", showing_title="Dune C.A.")

    movies_row = film_to_dict(film)["present_in"][0]
    showings_row = showings_to_json([film], "2026-12-04", "2026-12-11")["showings"][0]

    assert movies_row["display_title"] == "Dune C.A."
    assert showings_row["display_title"] == "Dune C.A."


def test_cache_round_trip_preserves_the_room_form(tmp_path, monkeypatch):
    """La cache per cinema conserva il grezzo UCI, così il fallback non lo perde."""
    monkeypatch.setattr(main_module, "CACHE_DIR", tmp_path)
    film = _film("Mustang", "UCI", showing_title="Mustang C.A.")

    main_module._save_cache("uci-perugia", [film])
    loaded = main_module._load_cache("uci-perugia")

    assert loaded is not None
    assert loaded[0].present_in[0].display_title == "Mustang C.A."


def test_dict_to_film_restores_the_room_form_from_movies_json():
    """`_dict_to_film` (delta con la run precedente) ricostruisce il campo."""
    film = _film("Mustang", "UCI", showing_title="Mustang C.A.")

    restored = _dict_to_film(film_to_dict(film))

    assert restored.present_in[0].display_title == "Mustang C.A."
