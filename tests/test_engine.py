import csv
import json
from pathlib import Path

import pytest

from src.engine import (
    MAX_TEXT_LEN,
    _tokenize,
    audit_tonal_consistency,
    convert_input_shortcuts,
    load_rules,
    normalize_orthography,
    segment_syllables,
    validate_characters,
)

ROOT = Path(__file__).resolve().parent.parent
DANE_CASES = json.loads((ROOT / "tests" / "data" / "dane_cases.json").read_text(encoding="utf-8"))
IGA_JAMA = ROOT / "benchmark" / "data" / "iga-jama-proverbes-devinettes.tsv"


# ---- Konabéré : parité avec DANÈ (packages/konabere) ----

@pytest.mark.parametrize("form", DANE_CASES["valid_forms"])
def test_dane_valid_forms_are_accepted(form):
    res = validate_characters(form, "konabere", mode="form")
    assert res["is_valid"] is True, res["issues"]


@pytest.mark.parametrize("form", DANE_CASES["invalid_forms"])
def test_dane_invalid_forms_are_rejected(form):
    assert validate_characters(form, "konabere", mode="form")["is_valid"] is False


@pytest.mark.parametrize("typed,expected", DANE_CASES["input_shortcuts"])
def test_dane_input_shortcuts(typed, expected):
    assert convert_input_shortcuts(typed, load_rules("konabere")) == expected


def test_attested_sentences_are_valid_text():
    """Les 163 proverbes et devinettes du recueil d'Iga Jama (CC BY 4.0)
    sont du konabéré attesté : aucune erreur ne doit être signalée."""
    rows = list(csv.DictReader(IGA_JAMA.open(encoding="utf-8"), delimiter="\t"))
    texts = [r[c].strip() for r in rows for c in ("texte", "reponse") if r[c].strip()]
    assert len(texts) > 150
    invalid = [t for t in texts if not validate_characters(t, "konabere")["is_valid"]]
    assert invalid == []


# ---- Konabéré : comportements des outils ----

def test_normalize_applies_shortcuts_to_isolated_form():
    res = normalize_orthography("hu'-n", "konabere")
    assert res["normalized_text"] == "húún"
    assert res["input_shortcuts_applied"] is True


def test_normalize_keeps_elision_apostrophes_in_sentences():
    text = "Kʋrʋ digi kuuu, sɩɩn m'a bɔɔ kou."
    res = normalize_orthography(text, "konabere")
    assert res["normalized_text"] == text
    assert res["input_shortcuts_applied"] is False


def test_normalize_fixes_confusable_letters():
    res = normalize_orthography("kıgı", "konabere")
    assert res["normalized_text"] == "kɩgɩ"
    assert {r["rule"] for r in res["replacements_applied"]} == {"confusable"}


def test_validate_rejects_letters_outside_alphabet():
    res = validate_characters("sac", "konabere")
    assert res["is_valid"] is False
    assert "c" in res["issues"][0]["reason"]


def test_validate_explains_turkish_dotless_i():
    res = validate_characters("kıgı", "konabere")
    assert res["is_valid"] is False
    assert "U+0269" in res["issues"][0]["reason"]


def test_validate_rejects_tilde_and_macron():
    assert validate_characters("sãa", "konabere")["is_valid"] is False
    assert validate_characters("sāa", "konabere")["is_valid"] is False


def test_validate_rejects_tone_on_consonant_in_text():
    assert validate_characters("ś ma", "konabere")["is_valid"] is False


def test_segment_keeps_digraphs_and_tone_marks():
    words = segment_syllables("ŋmɛ́nɩ gbànáá", "konabere")["words"]
    assert words[0]["syllables"] == ["ŋmɛ́", "nɩ"]
    assert words[1]["syllables"] == ["gbà", "náá"]


def test_audit_reads_tones_vowel_by_vowel():
    res = audit_tonal_consistency("húún", "huun", "konabere")
    assert res["tonal_preservation_score"] == 0.0
    drift = res["tonal_drifts"][0]
    assert drift["expected_tones"] == ["haut", "haut"]
    assert drift["actual_tones"] == ["moyen", "moyen"]
    assert drift["lost_tones"] == ["haut", "haut"]


def test_audit_same_text_is_100_percent():
    res = audit_tonal_consistency("sàa ɩ ma", "sàa ɩ ma", "konabere")
    assert res["tonal_preservation_score"] == 100.0
    assert res["tonal_drifts"] == []


def test_audit_handles_length_mismatch():
    res = audit_tonal_consistency("sàa", "sàa ɩ ma", "konabere")
    assert res["compared_tokens"] == 1
    assert res["tonal_preservation_score"] == 100.0
    assert [w["word"] for w in res["extra_words"]] == ["ɩ", "ma"]


# ---- Autres langues (packs expérimentaux, comportement historique) ----

def test_bambara_ascii_fallbacks():
    res = normalize_orthography("N be' taa Bamako", "bambara")
    assert res["normalized_text"] == "N bɛ taa Bamako"


def test_fongbe_accepts_tone_marks():
    res = validate_characters("gbɛ́ kɔ́", "fongbe")
    assert res["is_valid"] is True, res["issues"]


def test_fongbe_segment_preserves_digraphs():
    res = segment_syllables("gbɛkɛ kpan", "fongbe")
    assert res["words"][0]["syllables"] == ["gbɛ", "kɛ"]
    assert res["words"][1]["syllables"] == ["kpan"]


# ---- Non-régression ----

def test_tokenize_keeps_combining_marks():
    r"""Régression : \w+ coupait 'Àwɔ̀n' en ['Àwɔ', 'n']."""
    assert _tokenize("Àwɔ̀n gbɛ́ kɔ́") == ["Àwɔ̀n", "gbɛ́", "kɔ́"]


def test_unsupported_language():
    with pytest.raises(ValueError, match="Langue non supportée"):
        normalize_orthography("test", "klingon")


def test_text_too_long():
    with pytest.raises(ValueError, match="trop long"):
        validate_characters("a" * (MAX_TEXT_LEN + 1), "konabere")


def test_invalid_mode():
    with pytest.raises(ValueError, match="mode"):
        validate_characters("saa", "konabere", mode="strict")
