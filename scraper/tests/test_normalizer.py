"""Test della normalizzazione titoli, fuzzy match e parsing durate."""

from __future__ import annotations

from scraper.normalizer import fuzzy_match, normalize_duration, normalize_title, strip_c_a_suffix, title_key


def test_normalize_title():
    assert normalize_title("  Hello   World  ") == "Hello World"
    assert normalize_title("FILM: The Beginning") == "FILM: The Beginning"
    assert normalize_title("Film (2024)") == "Film"
    assert normalize_title("") == ""


def test_keeps_trailing_number_in_title():
    # Un numero finale è parte del titolo: «Amori e incantesimi 2» è il sequel
    # di «Amori e incantesimi», non la stessa scheda
    assert normalize_title("Amori e incantesimi 2") == "Amori e incantesimi 2"
    assert normalize_title("Amori e incantesimi 2") != normalize_title("Amori e incantesimi")


def test_still_removes_year_in_brackets():
    assert normalize_title("Dune (2021)") == "Dune"
    assert not normalize_title("Dune (2021)").endswith("2021")


def test_strip_c_a_suffix_removes_only_the_trailing_marker():
    assert strip_c_a_suffix("Mustang C.A.") == "Mustang"
    assert strip_c_a_suffix("Mustang C.A") == "Mustang"
    assert strip_c_a_suffix("C.A. dentro il titolo") == "C.A. dentro il titolo"
    assert strip_c_a_suffix("") == ""


def test_sequel_and_first_film_are_not_matched():
    assert not fuzzy_match("Amori e incantesimi 2", "Amori e incantesimi")


def test_title_key():
    assert title_key("hello world") == "helloworld"
    assert title_key("Hello World") == "helloworld"
    assert title_key("  Hello   World  ") == "helloworld"
    assert title_key("") == ""


def test_normalize_duration():
    assert normalize_duration(None) is None
    assert normalize_duration("") is None
    assert normalize_duration("120") == "120 min"
    assert normalize_duration("96 min") == "96 min"
    assert normalize_duration(" 134 min  ") == "134 min"
    assert normalize_duration("100 minuti") == "100 min"
    assert normalize_duration("01:45") == "105 min"
    assert normalize_duration("1:45:30") == "106 min"
    assert normalize_duration("1h 30m") == "90 min"
    assert normalize_duration("2h") == "120 min"
    # ISO 8601 schema.org: rete di sicurezza se l'estrattore non converte già
    assert normalize_duration("PT102M") == "102 min"
    assert normalize_duration("PT1H49M") == "109 min"


# --- fuzzy_match ---


def test_fuzzy_identical_strings_match():
    assert fuzzy_match("Dune", "Dune")


def test_fuzzy_case_insensitive_match():
    assert fuzzy_match("DUNE", "dune")


def test_fuzzy_matches_after_normalization():
    # Year suffix stripped → same title_key
    assert fuzzy_match("Dune (2021)", "Dune")


def test_fuzzy_does_not_merge_a_part_two_sequel():
    # «Dune Part Two» è il seguito, non una variante di «Dune»: il marcatore
    # «Part» più un numero è una coda di sequel, non un contenimento legittimo
    assert not fuzzy_match("Dune", "Dune Part Two")
    assert not fuzzy_match("Dune Part Two", "Dune")


def test_fuzzy_does_not_merge_a_roman_numeral_sequel():
    # «Rocky II» contiene «Rocky» come stringa, ma il numero romano è parte del
    # titolo: il seguito resta un film diverso dal primo
    assert fuzzy_match("Rocky II", "Rocky") is False
    assert fuzzy_match("Rocky", "Rocky II") is False


def test_fuzzy_does_not_merge_a_parte_marker_sequel():
    # «Parte» più numero romano: stesso sequel scritto all'italiana
    assert fuzzy_match("Il Padrino Parte II", "Il Padrino") is False
    assert fuzzy_match("Il Padrino", "Il Padrino Parte II") is False


def test_fuzzy_still_merges_a_containment_without_sequel_tail():
    # la guardia anti-sequel non deve spegnere il contenimento legittimo:
    # la riedizione lunga contiene la forma breve senza essere un seguito
    assert fuzzy_match("Cars - Motori Ruggenti", "CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO")


def test_fuzzy_small_typo_matches():
    # edit_distance("oppenheimer", "openheimer") = 1 ≤ threshold 2
    assert fuzzy_match("Oppenheimer", "Openheimer")


def test_fuzzy_completely_different_titles_no_match():
    assert not fuzzy_match("Oppenheimer", "Barbie")


def test_fuzzy_short_different_titles_no_match():
    # edit_distance("it", "ai") = 2, threshold = max(2, 2//4=0) = 2 → matches
    # better: "it" vs "up" — distance = 2, threshold = 2 → True
    # use titles that clearly differ: "it" vs "us"
    # edit_distance("it", "us") = 2, len("it")=2, threshold=max(2,0)=2 → True (boundary)
    # Use 4-char titles with distance 3: "dune" vs "ring"
    # d≠r, u≠i, n=n, e≠g → 3 substitutions, threshold=max(2,1)=2 → False
    assert not fuzzy_match("Dune", "Ring")


def test_fuzzy_short_titles_with_two_substitutions_no_match():
    # «HOME» (cortometraggio 2020) e «Hexe» (animazione 2026) sono film diversi:
    # su 4 caratteri due sostituzioni non sono un refuso, e senza questa guardia
    # la dedup cross-fonte fondeva le due schede (caso Esperia 3-4/12).
    assert not fuzzy_match("HOME", "Hexe")


def test_fuzzy_symmetric():
    assert fuzzy_match("Openheimer", "Oppenheimer") == fuzzy_match("Oppenheimer", "Openheimer")


def test_fuzzy_both_empty_match():
    assert fuzzy_match("", "")
