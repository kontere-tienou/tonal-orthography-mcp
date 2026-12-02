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