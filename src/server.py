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
def normalize_orthography(text: str, language: str = "konabere") -> dict[str, Any]:
    """Normalize Unicode NFC and convert legacy ASCII digraphs/apostrophes into standard African orthography."""
    return _normalize(text=text, language=language)


@mcp.tool()
def validate_characters(text: str, language: str = "konabere") -> dict[str, Any]:
    """Validate every character and tonal diacritic against the target language alphabet inventory."""
    return _validate(text=text, language=language)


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
