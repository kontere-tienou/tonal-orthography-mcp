from typing import Any
from fastmcp import FastMCP
from src.engine import (
    audit_tonal_consistency as _audit,
    normalize_orthography as _normalize,
    segment_syllables as _segment,
    validate_characters as _validate,
)

mcp = FastMCP("African-Orthography-Tonal-MCP")


@mcp.tool()
def normalize_orthography(
    text: str, language: str = "konabere", mode: str = "auto"
) -> dict[str, Any]:
    """Normalize to Unicode NFC, fix look-alike letters (e.g. Turkish ı -> Konabéré ɩ) and ASCII
    fallbacks. For Konabéré, also convert the DANÈ keyboard shortcuts typed after a vowel
    (' high tone, ` low tone, - long vowel: hu'-n -> húún). mode: "auto" applies shortcuts only
    to an isolated word, "form" always, "text" never (apostrophes in sentences are elisions)."""
    return _normalize(text=text, language=language, mode=mode)


@mcp.tool()
def validate_characters(
    text: str, language: str = "konabere", mode: str = "text"
) -> dict[str, Any]:
    """Validate every letter and tone mark against the language's alphabet and tone convention,
    with the position and reason of each issue. mode: "text" for sentences (capitals, punctuation
    and elision apostrophes allowed) or "form" for one stored dictionary form (same verdict as
    DANÈ's checker for Konabéré)."""
    return _validate(text=text, language=language, mode=mode)


@mcp.tool()
def segment_syllables(text: str, language: str = "konabere") -> dict[str, Any]:
    """Segment words into phonotactically valid syllables (V, CV, CVV, CVN, CCV) respecting digraphs."""
    return _segment(text=text, language=language)


@mcp.tool()
def audit_tonal_consistency(
    source_text: str, generated_text: str, language: str = "konabere"
) -> dict[str, Any]:
    """Audit LLM-generated text against a reference text to detect stripped tone marks and score preservation."""
    return _audit(
        source_text=source_text, generated_text=generated_text, language=language
    )


if __name__ == "__main__":
    mcp.run(transport="http", port=8000)
