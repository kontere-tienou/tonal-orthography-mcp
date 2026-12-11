"""Smoke test contre un serveur lancé avec `python -m src.server`."""
import asyncio

from fastmcp import Client


async def main() -> None:
    async with Client("http://127.0.0.1:8000/mcp") as client:
        tools = await client.list_tools()
        print(f"Tools disponibles : {[t.name for t in tools]}")

        r = await client.call_tool("normalize_orthography", {"text": "hu'-n", "language": "konabere"})
        assert r.data["normalized_text"] == "húún", r.data
        print("✅ normalize_orthography")

        r = await client.call_tool("validate_characters", {"text": "sac kıgı", "language": "konabere"})
        assert r.data["issue_count"] == 3, r.data
        print("✅ validate_characters")

        r = await client.call_tool("segment_syllables", {"text": "ŋmɛ́nɩ gbànáá", "language": "konabere"})
        assert r.data["words"][0]["syllables"] == ["ŋmɛ́", "nɩ"], r.data
        print("✅ segment_syllables")

        r = await client.call_tool(
            "audit_tonal_consistency",
            {"source_text": "húún", "generated_text": "huun", "language": "konabere"},
        )
        assert r.data["tonal_drifts"][0]["lost_tones"] == ["haut", "haut"], r.data
        print("✅ audit_tonal_consistency")

        print("\n🎉 Tous les tools répondent correctement !")


if __name__ == "__main__":
    asyncio.run(main())
