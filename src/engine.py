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


def _is_isolated_form(text: str) -> bool:
    """Une forme isolée = un seul mot (pas d'espace). La convention DANÈ
    n'applique les raccourcis de saisie qu'aux formes isolées (ADR 0003)."""
    return len(text.split()) <= 1


def convert_input_shortcuts(raw: str, rules: dict[str, Any]) -> str:
    """Port de `convertirSaisie` (DANÈ, packages/konabere/src/saisie.ts).

    Juste après une voyelle : ' → ton haut, ` → ton bas, - → voyelle tirée
    (doublée avec son ton). Le dernier signe tapé l'emporte. Après une
    consonne, l'apostrophe reste une apostrophe d'élision (n'a).
    """
    shortcuts = rules["input_shortcuts"]
    tone = rules["tone_convention"]
    vowels = set(rules["vowels"])
    tone_marks = set(tone["marks"])
    high = next(m for m, n in tone["marks"].items() if n == "haut")
    low = next(m for m, n in tone["marks"].items() if n == "bas")

    text = raw or ""
    for variant in shortcuts.get("apostrophe_variants", []):
        text = text.replace(variant, "'")
    text = unicodedata.normalize("NFD", text).lower()

    units: list[list[str]] = []  # [lettre, ton]
    for c in text:
        last = units[-1] if units else None
        after_vowel = last is not None and last[0] in vowels
        if after_vowel and c == shortcuts["high"]:
            last[1] = high
        elif after_vowel and c == shortcuts["low"]:
            last[1] = low
        elif after_vowel and c == shortcuts["long"]:
            units.append([last[0], last[1]])
        elif after_vowel and c in tone_marks:
            last[1] = c
        else:
            units.append([c, ""])

    out = "".join(letter + mark for letter, mark in units)
    out = re.sub(r"\s+", " ", out).strip()
    return unicodedata.normalize("NFC", out)


def normalize_orthography(text: str, language: str, mode: str = "auto") -> dict[str, Any]:
    """Normalise un texte.

    mode = "auto" (défaut) : raccourcis de saisie appliqués seulement à une
    forme isolée (un mot) ; "form" : toujours ; "text" : jamais.
    """
    _check_length(text)
    if mode not in {"auto", "form", "text"}:
        raise ValueError("mode doit valoir 'auto', 'form' ou 'text'")
    rules = load_rules(language)
    normalized = unicodedata.normalize("NFC", text)
    replacements_applied: list[dict[str, str]] = []

    for wrong, right in rules.get("confusables", {}).items():
        count = normalized.count(wrong)
        if count:
            normalized = normalized.replace(wrong, right)
            replacements_applied.extend(
                {"from": wrong, "to": right, "rule": "confusable"} for _ in range(count)
            )

    for legacy, standard in sorted(
        rules.get("ascii_fallbacks", {}).items(), key=lambda item: len(item[0]), reverse=True
    ):
        pattern = re.compile(re.escape(legacy), flags=re.IGNORECASE)

        def _replace(match: re.Match[str]) -> str:
            matched = match.group(0)
            target = standard.upper() if matched.isupper() else standard
            replacements_applied.append({"from": matched, "to": target, "rule": "ascii_fallback"})
            return target

        normalized = pattern.sub(_replace, normalized)

    shortcuts_applied = False
    if "input_shortcuts" in rules and (
        mode == "form" or (mode == "auto" and _is_isolated_form(normalized))
    ):
        converted = convert_input_shortcuts(normalized, rules)
        if converted != normalized:
            replacements_applied.append(
                {"from": normalized, "to": converted, "rule": "input_shortcuts"}
            )
            normalized = converted
        shortcuts_applied = True

    normalized = unicodedata.normalize("NFC", normalized)
    return {
        "language": rules["language"],
        "original_text": text,
        "normalized_text": normalized,
        "replacements_applied": replacements_applied,
        "input_shortcuts_applied": shortcuts_applied,
    }


def _issue(index: int, character: str, reason: str) -> dict[str, Any]:
    return {"index": index, "character": character, "reason": reason}


def _letter_advice(c: str, rules: dict[str, Any]) -> str:
    right = rules.get("confusables", {}).get(c) or rules.get("confusables", {}).get(c.lower())
    if right:
        return f" Utilisez {right} (U+{ord(right):04X}), pas {c} (U+{ord(c):04X})."
    return ""


def _validate_form(word: str, rules: dict[str, Any]) -> list[dict[str, Any]]:
    """Port de `verifierEcriture` (DANÈ, saisie.ts) : forme stockée stricte
    (NFC, minuscules, un seul espace, tons sur les voyelles)."""
    name = rules["display_name"]
    if not word:
        return [_issue(0, "", "Forme vide.")]
    if word != unicodedata.normalize("NFC", word):
        return [_issue(0, word, "Encodage non normalisé (NFC).")]
    vowels = set(rules["vowels"])
    consonants = {c for c in rules["alphabet"] if len(c) == 1} - vowels
    tone_marks = set(rules["tone_convention"]["marks"])
    letters = list(unicodedata.normalize("NFD", word))
    prev = ""
    for i, c in enumerate(letters):
        if c in vowels or c in consonants:
            prev = c
            continue
        if c in tone_marks:
            if prev not in vowels:
                return [_issue(i, c, f"Accent de ton après « {prev or 'rien'} » : le ton se met sur une voyelle.")]
            prev = c
            continue
        if c == "'":
            nxt = letters[i + 1] if i + 1 < len(letters) else ""
            if prev not in consonants or not (nxt in vowels or nxt in consonants):
                return [_issue(i, c, "Apostrophe mal placée : après une voyelle, ' note le ton haut (tapez sa' pour sá).")]
            prev = c
            continue
        if c == " ":
            if prev == " " or i == 0 or i == len(letters) - 1:
                return [_issue(i, c, "Espace en trop.")]
            prev = c
            continue
        if c in {"-", "`"}:
            return [_issue(i, c, f"Le signe « {c} » doit suivre une voyelle (ex. sa{c}).")]
        advice = rules.get("diacritic_advice", {}).get(c)
        if advice:
            return [_issue(i, c, f"Signe U+{ord(c):04X} refusé : {advice}.")]
        return [_issue(i, c, f"Lettre « {c} » hors de l'alphabet {name}.{_letter_advice(c, rules)}")]
    return []


def _validate_text_toned(text: str, rules: dict[str, Any]) -> list[dict[str, Any]]:
    """Texte courant (phrases) : majuscules, ponctuation et apostrophes
    d'élision admises ; lettres et tons vérifiés comme dans DANÈ."""
    name = rules["display_name"]
    vowels = set(rules["vowels"])
    letters_ok = {c for c in rules["alphabet"] if len(c) == 1}
    tone_marks = set(rules["tone_convention"]["marks"])
    max_marks = rules["tone_convention"].get("max_marks_per_vowel", 1)
    nfd = unicodedata.normalize("NFD", text)
    issues: list[dict[str, Any]] = []
    i = 0
    while i < len(nfd):
        c = nfd[i]
        cat = unicodedata.category(c)
        if c == "`":
            issues.append(_issue(i, c, "Raccourci « ` » non converti : utilisez à (ton bas)."))
            i += 1
            continue
        if c.isspace() or cat.startswith(("P", "N", "S")):
            i += 1
            continue
        j = i + 1
        while j < len(nfd) and unicodedata.category(nfd[j]) == "Mn":
            j += 1
        cluster = nfd[i:j]
        base, marks = c.lower(), list(nfd[i + 1 : j])
        if cat == "Mn":
            issues.append(_issue(i, cluster, f"Marque U+{ord(c):04X} sans lettre de base."))
        elif base not in letters_ok:
            issues.append(_issue(i, cluster, f"Lettre « {c} » hors de l'alphabet {name}.{_letter_advice(c, rules)}"))
        else:
            for m in marks:
                if m not in tone_marks:
                    advice = rules.get("diacritic_advice", {}).get(m)
                    reason = f"Signe U+{ord(m):04X} refusé sur « {unicodedata.normalize('NFC', cluster)} »"
                    issues.append(_issue(i, cluster, reason + (f" : {advice}." if advice else ".")))
                elif base not in vowels:
                    issues.append(_issue(i, cluster, f"Accent de ton sur « {c} » : le ton se met sur une voyelle."))
            if sum(m in tone_marks for m in marks) > max_marks:
                issues.append(_issue(i, cluster, "Plusieurs accents de ton sur la même voyelle : un seul ton par voyelle (voyelle tirée = voyelle doublée)."))
        i = j
    return issues


def validate_characters(text: str, language: str, mode: str = "text") -> dict[str, Any]:
    """Valide un texte. mode = "text" (phrases, défaut) ou "form" (forme
    stockée stricte, même verdict que DANÈ quand la langue a une
    convention tonale)."""
    _check_length(text)
    if mode not in {"text", "form"}:
        raise ValueError("mode doit valoir 'text' ou 'form'")
    rules = load_rules(language)
    if "tone_convention" in rules:
        issues = _validate_form(text, rules) if mode == "form" else _validate_text_toned(text, rules)
        return {
            "language": rules["language"],
            "mode": mode,
            "is_valid": len(issues) == 0,
            "issue_count": len(issues),
            "issues": issues,
        }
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
        elif tokens and unicodedata.category(word[i]) == "Mn":
            # Marque combinante (ex. ton sur ɛ, qui n'a pas de forme précomposée) :
            # elle reste attachée à la lettre précédente.
            tokens[-1] += word[i]
            i += 1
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


def _tonal_profile(word: str, rules: dict[str, Any] | None = None) -> list[str]:
    """Liste ordonnée des tons d'un mot.

    Avec une convention tonale (konabéré/DANÈ) : un ton par voyelle, une
    voyelle sans marque porte le ton moyen (comme `tonsParVoyelle`).
    Sinon : seulement les marques présentes.
    """
    nfd = unicodedata.normalize("NFD", word)
    if rules and "tone_convention" in rules:
        conv = rules["tone_convention"]
        vowels = set(rules["vowels"])
        tones: list[str] = []
        for k, c in enumerate(nfd):
            if c.lower() in vowels:
                nxt = nfd[k + 1] if k + 1 < len(nfd) else ""
                tones.append(conv["marks"].get(nxt, conv["unmarked"]))
        return tones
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
            s_tones = _tonal_profile(s_word, rules)
            g_tones = _tonal_profile(g_word, rules)
            if "tone_convention" in rules:
                lost = [s for s, g in zip(s_tones, g_tones) if s != g]
            else:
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