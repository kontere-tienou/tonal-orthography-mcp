import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

RULES_DIR = Path(__file__).resolve().parent.parent / "rules"

# IMPORTANT: \w+ seul coupe les mots sur les accents combinants (ex: "ɔ̀"
# = "ɔ" + U+0300), car \w exclut la catégorie Unicode Mn (Mark, nonspacing).
# On inclut donc explicitement U+0300–U+036F pour garder les diacritiques
# attachés à leur lettre de base lors de la tokenisation.
_WORD_RE = re.compile(r"[^\W\d_][\w\u0300-\u036f]*", re.UNICODE)

MAX_TEXT_LEN = 50_000

# Mapping des marques combinantes vers le nom du ton
TON_NAMES = {
    "\u0301": "haut",    # accent aigu ˊ
    "\u0300": "bas",     # accent grave ˋ
    "\u0304": "moyen",   # macron ˉ
    "\u030C": "montant", # caron ˇ
    "\u0302": "circonflexe",
}


def _check_length(*texts: str) -> None:
    """Vérifie qu'aucun texte ne dépasse MAX_TEXT_LEN."""
    for t in texts:
        if len(t) > MAX_TEXT_LEN:
            raise ValueError(
                f"Texte trop long ({len(t)} > {MAX_TEXT_LEN} caractères)"
            )


def load_rules(language: str) -> dict[str, Any]:
    lang_key = language.strip().lower()
    rule_path = RULES_DIR / f"{lang_key}.json"
    if not rule_path.exists():
        available = sorted(p.stem for p in RULES_DIR.glob("*.json"))
        raise ValueError(
            f"Langue non supportée: '{language}'. "
            f"Langues disponibles: {', '.join(available) if available else '(aucune)'}"
        )
    return json.loads(rule_path.read_text(encoding="utf-8"))


def normalize_orthography(text: str, language: str) -> dict[str, Any]:
    _check_length(text)
    rules = load_rules(language)
    normalized = unicodedata.normalize("NFC", text)
    replacements_applied: list[dict[str, str]] = []

    for legacy, standard in sorted(
        rules["ascii_fallbacks"].items(), key=lambda item: len(item[0]), reverse=True
    ):
        pattern = re.compile(re.escape(legacy), flags=re.IGNORECASE)

        def _replace(match: re.Match[str]) -> str:
            matched = match.group(0)
            target = standard.upper() if matched.isupper() else standard
            replacements_applied.append({"from": matched, "to": target})
            return target

        normalized = pattern.sub(_replace, normalized)

    normalized = unicodedata.normalize("NFC", normalized)
    return {
        "language": rules["language"],
        "original_text": text,
        "normalized_text": normalized,
        "replacements_applied": replacements_applied,
    }


def validate_characters(text: str, language: str) -> dict[str, Any]:
    _check_length(text)
    rules = load_rules(language)
    nfd_text = unicodedata.normalize("NFD", text)
    valid_bases = set(rules["alphabet"])
    valid_diacritics = set(rules["allowed_diacritics"])
    issues: list[dict[str, Any]] = []

    i = 0
    while i < len(nfd_text):
        char = nfd_text[i]
        if char.isspace() or unicodedata.category(char).startswith(("P", "N")):
            i += 1
            continue

        base = char.lower()
        marks: list[str] = []
        j = i + 1
        # On collecte les marques combinantes qui suivent (catégorie Mn)
        while j < len(nfd_text) and unicodedata.category(nfd_text[j]) == "Mn":
            marks.append(nfd_text[j])
            j += 1

        cluster = nfd_text[i:j]  # ex: "ɛ\u0301" pour ɛ́

        if base not in valid_bases:
            issues.append({
                "index": i,
                "character": cluster,
                "reason": f"Base character '{base}' is not in the {rules['display_name']} alphabet.",
            })
        else:
            for mark in marks:
                if mark not in valid_diacritics:
                    issues.append({
                        "index": i,
                        "character": cluster,
                        "reason": f"Unsupported diacritic U+{ord(mark):04X} on '{cluster}'.",
                    })

        i = j

    return {
        "language": rules["language"],
        "is_valid": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
    }


def _syllabify_word(word: str, vowels: set[str], digraphs: list[str]) -> list[str]:
    tokens: list[str] = []
    i = 0
    sorted_digraphs = sorted(digraphs, key=len, reverse=True)

    while i < len(word):
        matched_dg = None
        for dg in sorted_digraphs:
            if word[i : i + len(dg)].lower() == dg:
                matched_dg = word[i : i + len(dg)]
                break
        if matched_dg:
            tokens.append(matched_dg)
            i += len(matched_dg)
        else:
            tokens.append(word[i])
            i += 1

    def is_vowel(tok: str) -> bool:
        base = unicodedata.normalize("NFD", tok)[0].lower()
        return base in vowels

    syllables: list[str] = []
    current: list[str] = []

    for idx, tok in enumerate(tokens):
        current.append(tok)
        if is_vowel(tok):
            next_is_vowel = idx + 1 < len(tokens) and is_vowel(tokens[idx + 1])
            if not next_is_vowel:
                if (
                    idx + 1 < len(tokens)
                    and tokens[idx + 1].lower() in {"n", "m", "ŋ"}
                    and (idx + 2 == len(tokens) or not is_vowel(tokens[idx + 2]))
                ):
                    continue
                syllables.append("".join(current))
                current = []
        elif len(current) > 1 and any(is_vowel(t) for t in current):
            syllables.append("".join(current))
            current = []

    if current:
        if syllables:
            syllables[-1] += "".join(current)
        else:
            syllables.append("".join(current))

    return syllables


def segment_syllables(text: str, language: str) -> dict[str, Any]:
    _check_length(text)
    rules = load_rules(language)
    vowels = set(rules["vowels"])
    words = re.findall(
        r"[^\s\d.,!?;:\"()\[\]{}]+", unicodedata.normalize("NFC", text)
    )

    segmented_words = []
    for word in words:
        syllables = _syllabify_word(word, vowels, rules["digraphs"])
        segmented_words.append(
            {
                "word": word,
                "syllables": syllables,
                "hyphenated": "-".join(syllables),
                "syllable_count": len(syllables),
            }
        )

    return {
        "language": rules["language"],
        "word_count": len(segmented_words),
        "words": segmented_words,
    }


def _tokenize(text: str) -> list[str]:
    """Tokenise un texte en mots Unicode, en gardant les diacritiques
    combinants attachés à leur lettre de base."""
    return _WORD_RE.findall(unicodedata.normalize("NFC", text))


def _strip_tones(s: str) -> str:
    """Retire tous les accents combinants et met en minuscules."""
    nfd = unicodedata.normalize("NFD", s)
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn").lower()


def _tonal_profile(word: str) -> list[str]:
    """Retourne la liste ordonnée des tons présents dans un mot."""
    nfd = unicodedata.normalize("NFD", word)
    return [TON_NAMES[c] for c in nfd if c in TON_NAMES]


def _align_words(src: list[str], gen: list[str]) -> list[tuple[int, int]]:
    """Aligne les mots source/générés par similarité (insensible aux tons)."""
    sm = SequenceMatcher(
        a=[_strip_tones(w) for w in src],
        b=[_strip_tones(w) for w in gen],
    )
    pairs: list[tuple[int, int]] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            pairs.extend(zip(range(i1, i2), range(j1, j2)))
    return pairs


def audit_tonal_consistency(
    source_text: str, generated_text: str, language: str
) -> dict[str, Any]:
    _check_length(source_text, generated_text)
    rules = load_rules(language)
    src_words = _tokenize(source_text)
    gen_words = _tokenize(generated_text)

    pairs = _align_words(src_words, gen_words)

    exact_matches = 0
    tonal_drifts: list[dict[str, Any]] = []
    matched_src_idx: set[int] = set()
    matched_gen_idx: set[int] = set()

    for i, j in pairs:
        s_word, g_word = src_words[i], gen_words[j]
        matched_src_idx.add(i)
        matched_gen_idx.add(j)

        if s_word == g_word:
            exact_matches += 1
        elif _strip_tones(s_word) == _strip_tones(g_word):
            s_tones = _tonal_profile(s_word)
            g_tones = _tonal_profile(g_word)
            lost = [t for t in s_tones if t not in g_tones] or s_tones
            tonal_drifts.append({
                "position": str(i),
                "expected": s_word,
                "actual": g_word,
                "error_type": "diacritic_or_tone_loss",
                "expected_tones": s_tones,
                "actual_tones": g_tones,
                "lost_tones": lost,
            })

    missing_words = [
        {"position": str(i), "word": w}
        for i, w in enumerate(src_words)
        if i not in matched_src_idx
    ]
    extra_words = [
        {"position": str(j), "word": w}
        for j, w in enumerate(gen_words)
        if j not in matched_gen_idx
    ]

    compared = len(pairs)
    score = round((exact_matches / compared) * 100, 2) if compared > 0 else 0.0

    return {
        "language": rules["language"],
        "compared_tokens": compared,
        "exact_tonal_matches": exact_matches,
        "tonal_preservation_score": score,
        "tonal_drifts": tonal_drifts,
        "missing_words": missing_words,
        "extra_words": extra_words,
    }