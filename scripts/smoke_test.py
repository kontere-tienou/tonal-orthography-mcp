import asyncio
from fastmcp import Client

async def main():
    async with Client("http://127.0.0.1:8000/mcp") as client:
        tools = await client.list_tools()
        print(f"Tools disponibles : {[t.name for t in tools]}")

        r = await client.call_tool("normalize_orthography",
            {"text": "nye' ko'nabe're'", "language": "konabere"})
        assert r.data["normalized_text"] == "ɲɛ kɔnabɛrɛ", r.data
        print("✅ normalize_orthography")

        r = await client.call_tool("validate_characters",
            {"text": "kɔnabɛrɛ qx", "language": "konabere"})
        assert r.data["issue_count"] == 2, r.data
        print("✅ validate_characters")

        r = await client.call_tool("segment_syllables",
            {"text": "gbɛkɛ kpan", "language": "konabere"})
        assert r.data["words"][0]["syllables"] == ["gbɛ", "kɛ"], r.data
        print("✅ segment_syllables")

        r = await client.call_tool("audit_tonal_consistency",
            {"source_text": "Àwɔ̀n gbɛ́ kɔ́",
             "generated_text": "Awɔn gbɛ kɔ",
             "language": "konabere"})
        assert len(r.data["tonal_drifts"]) == 3, r.data
        print("✅ audit_tonal_consistency")

        print("\n🎉 Tous les tools répondent correctement !")

asyncio.run(main())