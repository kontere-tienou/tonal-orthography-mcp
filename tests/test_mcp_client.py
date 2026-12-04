import asyncio
import json
from fastmcp import Client

SERVER_URL = "http://127.0.0.1:8000/mcp"


async def main() -> None:
    async with Client(SERVER_URL) as client:
        tools = await client.list_tools()
        print("Connected tools:", [t.name for t in tools])

        norm_res = await client.call_tool(
            "normalize_orthography",
            {"text": "nye' ko'nabe're'", "language": "konabere"},
        )
        print("\n1. normalize_orthography:")
        print(json.dumps(norm_res.data, indent=2, ensure_ascii=False))

        val_res = await client.call_tool(
            "validate_characters",
            {"text": "kɔnabɛrɛ qx", "language": "konabere"},
        )
        print("\n2. validate_characters:")
        print(json.dumps(val_res.data, indent=2, ensure_ascii=False))

        seg_res = await client.call_tool(
            "segment_syllables",
            {"text": "gbɛkɛ kpan", "language": "konabere"},
        )
        print("\n3. segment_syllables:")
        print(json.dumps(seg_res.data, indent=2, ensure_ascii=False))

        audit_res = await client.call_tool(
            "audit_tonal_consistency",
            {
                "source_text": "Àwɔ̀n gbɛ́ kɔ́",
                "generated_text": "Awɔn gbɛ kɔ",
                "language": "konabere",
            },
        )
        print("\n4. audit_tonal_consistency:")
        print(json.dumps(audit_res.data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())