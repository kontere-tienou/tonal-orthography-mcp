from typing import Any
from importlib.metadata import PackageNotFoundError, version as _pkg_version

from fastmcp import FastMCP
from src.engine import (
    load_rules,
    audit_tonal_consistency as _audit,
    normalize_orthography as _normalize,
    segment_syllables as _segment,
    validate_characters as _validate,
)

mcp = FastMCP("African-Orthography-Tonal-MCP")

try:
    TOOL_VERSION = _pkg_version("tonal-orthography-mcp")
except PackageNotFoundError:  # dépôt utilisé sans installation
    TOOL_VERSION = "0.2.0"


def _with_provenance(tool: str, language: str, result: dict[str, Any]) -> dict[str, Any]:
    """Ajoute la provenance de la transformation (principe KURUKAN : transformations
    traçables) : quel outil, quelle version, quel pack de règles et sa source."""
    rules = load_rules(language)
    result["provenance"] = {
        "tool": tool,
        "tool_version": TOOL_VERSION,
        "rule_pack": rules["language"],
        "rule_pack_source": rules.get("source", "rules/" + rules["language"] + ".json"),
    }
    return result


@mcp.tool()
def normalize_orthography(
    text: str, language: str = "konabere", mode: str = "auto"
) -> dict[str, Any]:
    """Normalize to Unicode NFC, fix look-alike letters (e.g. Turkish ı -> Konabéré ɩ) and ASCII
    fallbacks. For Konabéré, also convert the DANÈ keyboard shortcuts typed after a vowel
    (' high tone, ` low tone, - long vowel: hu'-n -> húún). mode: "auto" applies shortcuts only
    to an isolated word, "form" always, "text" never (apostrophes in sentences are elisions)."""
    return _with_provenance("normalize_orthography", language, _normalize(text=text, language=language, mode=mode))


@mcp.tool()
def validate_characters(
    text: str, language: str = "konabere", mode: str = "text"
) -> dict[str, Any]:
    """Validate every letter and tone mark against the language's alphabet and tone convention,
    with the position and reason of each issue. mode: "text" for sentences (capitals, punctuation
    and elision apostrophes allowed) or "form" for one stored dictionary form (same verdict as
    DANÈ's checker for Konabéré)."""
    return _with_provenance("validate_characters", language, _validate(text=text, language=language, mode=mode))


@mcp.tool()
def segment_syllables(text: str, language: str = "konabere") -> dict[str, Any]:
    """Segment words into phonotactically valid syllables (V, CV, CVV, CVN, CCV) respecting digraphs."""
    return _with_provenance("segment_syllables", language, _segment(text=text, language=language))


@mcp.tool()
def audit_tonal_consistency(
    source_text: str, generated_text: str, language: str = "konabere"
) -> dict[str, Any]:
    """Audit LLM-generated text against a reference text to detect stripped tone marks and score preservation."""
    return _with_provenance(
        "audit_tonal_consistency",
        language,
        _audit(source_text=source_text, generated_text=generated_text, language=language),
    )


if __name__ == "__main__":
    mcp.run(transport="http", port=8000)
