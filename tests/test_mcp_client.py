"""Appels des outils à travers le protocole MCP (client FastMCP en mémoire,
sans serveur HTTP à démarrer)."""
import pytest
from fastmcp import Client

from src.server import mcp


@pytest.mark.asyncio
async def test_tools_are_listed():
    async with Client(mcp) as client:
        names = {t.name for t in await client.list_tools()}
    assert names == {
        "normalize_orthography",
        "validate_characters",
        "segment_syllables",
        "audit_tonal_consistency",
    }


@pytest.mark.asyncio
async def test_tool_calls_konabere():
    async with Client(mcp) as client:
        r = await client.call_tool("normalize_orthography", {"text": "hu'-n", "language": "konabere"})
        assert r.data["normalized_text"] == "húún"

        r = await client.call_tool("validate_characters", {"text": "kıgı", "language": "konabere"})
        assert r.data["is_valid"] is False

        r = await client.call_tool("segment_syllables", {"text": "ŋmɛ́nɩ", "language": "konabere"})
        assert r.data["words"][0]["hyphenated"] == "ŋmɛ́-nɩ"

        r = await client.call_tool(
            "audit_tonal_consistency",
            {"source_text": "húún", "generated_text": "huun", "language": "konabere"},
        )
        assert r.data["tonal_drifts"][0]["lost_tones"] == ["haut", "haut"]


@pytest.mark.asyncio
async def test_results_carry_provenance():
    async with Client(mcp) as client:
        r = await client.call_tool("validate_characters", {"text": "saa", "language": "konabere"})
    prov = r.data["provenance"]
    assert prov["tool"] == "validate_characters"
    assert prov["rule_pack"] == "konabere"
    assert "DANÈ" in prov["rule_pack_source"]
    assert prov["tool_version"]
