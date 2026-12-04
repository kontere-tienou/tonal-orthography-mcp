from src.engine import (
    audit_tonal_consistency,
    normalize_orthography,
    segment_syllables,
    validate_characters,
)


def test_normalize_konabere_fallbacks():
    res = normalize_orthography("nye' ko'nabe're'", "konabere")
    assert res["normalized_text"] == "ɲɛ kɔnabɛrɛ"
    assert len(res["replacements_applied"]) == 5


def test_validate_characters_catches_invalid_letter():
    valid = validate_characters("kɔnabɛrɛ", "konabere")
    assert valid["is_valid"] is True

    invalid = validate_characters("kɔnabɛrɛ qx", "konabere")
    assert invalid["is_valid"] is False
    assert invalid["issue_count"] == 2


def test_segment_syllables_preserves_digraphs():
    res = segment_syllables("gbɛkɛ kpan", "konabere")
    assert res["words"][0]["syllables"] == ["gbɛ", "kɛ"]
    assert res["words"][1]["syllables"] == ["kpan"]


def test_audit_tonal_consistency_detects_diacritic_drop():
    audit = audit_tonal_consistency(
        source_text="Àwɔ̀n gbɛ́ kɔ́",
        generated_text="Awɔn gbɛ kɔ",
        language="konabere",
    )
    assert audit["tonal_preservation_score"] == 0.0
    assert len(audit["tonal_drifts"]) == 3

def test_validate_characters_accepts_tonal_marks():
    """Les accents combinants isolés (ɛ́, ɔ̀, etc.) ne doivent pas être
    traités comme des caractères invalides."""
    res = validate_characters("gbɛ́ kɔ́", "konabere")
    assert res["is_valid"] is True, res["issues"]
    assert res["issue_count"] == 0

def test_tokenize_keeps_combining_marks():
    """Régression: \w+ coupait 'Àwɔ̀n' en ['Àwɔ', 'n']."""
    from src.engine import _tokenize
    assert _tokenize("Àwɔ̀n gbɛ́ kɔ́") == ["Àwɔ̀n", "gbɛ́", "kɔ́"]

def test_validate_characters_accepts_tonal_marks():
    """Régression: ɛ́, ɔ́ étaient rejetés comme 'base invalide'."""
    res = validate_characters("gbɛ́ kɔ́", "konabere")
    assert res["is_valid"] is True, res["issues"]

def test_audit_same_text_is_100_percent():
    res = audit_tonal_consistency("kɔnabɛrɛ", "kɔnabɛrɛ", "konabere")
    assert res["tonal_preservation_score"] == 100.0
    assert res["tonal_drifts"] == []

def test_audit_handles_length_mismatch():
    res = audit_tonal_consistency("kɔnabɛrɛ", "kɔnabɛrɛ ye wɛ", "konabere")
    assert res["compared_tokens"] == 1
    assert res["tonal_preservation_score"] == 100.0

def load_rules(language: str) -> dict[str, Any]:
    ...
    if not rule_path.exists():
        available = sorted(p.stem for p in RULES_DIR.glob("*.json"))
        raise ValueError(
            f"Langue non supportée: '{language}'. "
            f"Langues disponibles: {', '.join(available)}"
        )

        # ---- Tests de non-régression ----

def test_tokenize_keeps_combining_marks():
    """Régression: \w+ coupait 'Àwɔ̀n' en ['Àwɔ', 'n']."""
    from src.engine import _tokenize
    assert _tokenize("Àwɔ̀n gbɛ́ kɔ́") == ["Àwɔ̀n", "gbɛ́", "kɔ́"]


def test_validate_characters_accepts_tonal_marks():
    """Régression: ɛ́, ɔ́ étaient rejetés comme 'base invalide'."""
    res = validate_characters("gbɛ́ kɔ́", "konabere")
    assert res["is_valid"] is True, res["issues"]


def test_audit_same_text_is_100_percent():
    res = audit_tonal_consistency("kɔnabɛrɛ", "kɔnabɛrɛ", "konabere")
    assert res["tonal_preservation_score"] == 100.0
    assert res["tonal_drifts"] == []


def test_audit_handles_length_mismatch():
    res = audit_tonal_consistency("kɔnabɛrɛ", "kɔnabɛrɛ ye wɛ", "konabere")
    assert res["compared_tokens"] == 1
    assert res["tonal_preservation_score"] == 100.0


def test_normalize_unsupported_language():
    import pytest
    with pytest.raises(ValueError, match="Langue non supportée"):
        normalize_orthography("test", "francais")