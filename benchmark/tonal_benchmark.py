"""Benchmark : le même modèle, avec et sans les outils Tonal Orthography MCP.

Deux tâches, sur des données réelles (aucune phrase inventée) :

1. letters : restaurer l'orthographe konabéré (ɩ ʋ ɛ ɔ ɲ ŋ) de phrases attestées
   dégradées en ASCII. Phrases : Iga Jama, « Dayɩlɛɛ kɩnɩ Kuuro yɩra paasinii —
   Les proverbes et devinettes » (Tansila), CC BY 4.0. Changements : texte
   dégradé automatiquement par ce script (voir degrade()).
2. tones : appliquer la convention de saisie DANÈ (hu'-n → húún) sur les cas
   de test partagés avec DANÈ (tests/data/dane_cases.json). Ce sont des formes
   de test de la mécanique, pas des affirmations sur les vrais tons des mots.

Score déterministe : précision par caractère (distance d'édition), forme
exacte, et validité selon validate_characters.

    python -m src.server                         # terminal 1
    GEMINI_API_KEY=... python benchmark/tonal_benchmark.py --task tones
    GEMINI_API_KEY=... python benchmark/tonal_benchmark.py --limit 40
    python benchmark/tonal_benchmark.py --dry-run   # outils seuls, sans LLM

Quota gratuit Gemini : le script espace ses appels (--rpm, 12 par minute par
défaut), attend le délai demandé par Google en cas d'erreur 429, et enregistre
les résultats après chaque cas. Si le quota du jour est épuisé, il s'arrête
proprement ; relancez plus tard avec --resume pour reprendre où il s'était arrêté.
"""
import argparse
import asyncio
import csv
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any

from fastmcp import Client

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.engine import validate_characters  # noqa: E402

MCP_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8000/mcp")
DEFAULT_MODEL = os.getenv("BENCHMARK_MODEL", "gemini-2.5-flash")
LANGUAGE = "konabere"
IGA_JAMA = ROOT_DIR / "benchmark" / "data" / "iga-jama-proverbes-devinettes.tsv"
DANE_CASES = ROOT_DIR / "tests" / "data" / "dane_cases.json"
RESULTS_DIR = ROOT_DIR / "benchmark" / "results"
DEFAULT_RPM = float(os.getenv("BENCHMARK_RPM", "12"))

ASCII_MAP = {
    "ɩ": "i", "Ɩ": "I", "ʋ": "u", "Ʋ": "U", "ɛ": "e", "Ɛ": "E", "ɔ": "o", "Ɔ": "O",
    "ɲ": "ny", "Ɲ": "Ny", "ŋ": "ng", "Ŋ": "Ng",
}

LETTERS_INSTRUCTION = (
    "The following Konabéré (Kʋnabɩrɩ, ISO 639-3 bbo) sentence was typed on an ASCII keyboard, "
    "so the letters ɩ ʋ ɛ ɔ ɲ ŋ were replaced by i u e o ny ng. Restore the standard Konabéré "
    "orthography (30 letters: a b d e ɛ f g gb h i ɩ j k kp l m n ɲ ŋ ŋm o ɔ p r s t u ʋ w y). "
    "Keep words, punctuation and apostrophes unchanged otherwise. Output ONLY the sentence."
)
TONES_INSTRUCTION = (
    "Konabéré (DANÈ convention) writes high tone with an acute accent, low tone with a grave "
    "accent, and leaves mid tone unmarked. Typed right after a vowel: ' means high tone, ` means "
    "low tone, - doubles the vowel with its tone. After a consonant, ' is an elision apostrophe. "
    "Spaces are normalized and the form is lowercase. Convert this typed input into the written "
    "form. Output ONLY the form."
)
SYSTEM_WITH_TOOLS = (
    "You are a linguistic assistant for Konabéré. Before your final answer, call the MCP tools "
    "(normalize_orthography, validate_characters) with language='konabere' and fix every issue "
    "they report. Output ONLY the final text."
)


def degrade(text: str) -> str:
    """Remplace ɩ ʋ ɛ ɔ ɲ ŋ par leur approximation ASCII (les accents de ton restent)."""
    nfd = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFC", "".join(ASCII_MAP.get(c, c) for c in nfd))


def load_letter_cases(limit: int | None) -> list[dict[str, str]]:
    rows = list(csv.DictReader(IGA_JAMA.open(encoding="utf-8"), delimiter="\t"))
    cases = []
    for r in rows:
        ref = r["texte"].strip()
        if not ref or degrade(ref) == ref:
            continue
        num = r["numero"]
        cases.append({
            "task": "letters",
            "id": f"{r['type'][0].upper()}{num}",
            "reference": ref,
            "input": degrade(ref),
            "instruction": LETTERS_INSTRUCTION,
            "source": f"Iga Jama, p. {r['page']}, {r['type']} n° {num}",
        })
    return cases[:limit] if limit else cases


def load_tone_cases() -> list[dict[str, str]]:
    data = json.loads(DANE_CASES.read_text(encoding="utf-8"))
    return [
        {
            "task": "tones",
            "id": f"T{i + 1}",
            "reference": expected,
            "input": typed,
            "instruction": TONES_INSTRUCTION,
            "source": "DANÈ packages/konabere/test/konabere.test.ts",
        }
        for i, (typed, expected) in enumerate(data["input_shortcuts"])
    ]


def _levenshtein(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def score_output(case: dict[str, str], output: str) -> dict[str, Any]:
    ref = unicodedata.normalize("NFC", case["reference"])
    out = unicodedata.normalize("NFC", (output or "").strip())
    dist = _levenshtein(out, ref)
    mode = "form" if case["task"] == "tones" else "text"
    return {
        "char_accuracy": round(max(0.0, 1 - dist / max(1, len(ref))) * 100, 2),
        "exact": out == ref,
        "valid": validate_characters(out, LANGUAGE, mode=mode)["is_valid"] if out else False,
    }


def _extract_mcp_payload(call_result: Any) -> dict[str, Any]:
    if getattr(call_result, "data", None) is not None and isinstance(call_result.data, dict):
        return call_result.data
    content = getattr(call_result, "content", None) or []
    for block in content:
        text = getattr(block, "text", None)
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                return {"raw_text": text}
    return {}


def _mcp_tools_to_gemini_declarations(mcp_tools: list[Any]) -> list[Any]:
    from google.genai import types

    declarations: list[types.FunctionDeclaration] = []
    for tool in mcp_tools:
        schema = getattr(tool, "inputSchema", None) or {"type": "object", "properties": {}}
        properties: dict[str, types.Schema] = {}
        raw_props = schema.get("properties", {}) if isinstance(schema, dict) else {}
        required = set(schema.get("required", [])) if isinstance(schema, dict) else set()

        for prop_name, prop_def in raw_props.items():
            prop_type = str(prop_def.get("type", "string")).upper()
            type_enum = getattr(types.Type, prop_type, types.Type.STRING)
            properties[prop_name] = types.Schema(
                type=type_enum,
                description=prop_def.get("description", ""),
            )

        declarations.append(
            types.FunctionDeclaration(
                name=tool.name,
                description=tool.description or "",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties=properties,
                    required=list(required),
                ),
            )
        )
    return [types.Tool(function_declarations=declarations)]


class DailyQuotaExhausted(RuntimeError):
    """Le quota quotidien de l'API est épuisé : inutile d'attendre, il faut reprendre plus tard."""


class GeminiCaller:
    """Espace les appels generate_content (requêtes/minute) et réessaie sur 429/5xx."""

    def __init__(self, client: Any, rpm: float, max_retries: int) -> None:
        self.client = client
        self.min_interval = 60.0 / rpm if rpm > 0 else 0.0
        self.max_retries = max_retries
        self._last_call = 0.0
        self.calls = 0

    async def _pace(self) -> None:
        wait = self._last_call + self.min_interval - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_call = time.monotonic()

    @staticmethod
    def _retry_delay(err: Exception) -> float | None:
        """Délai demandé par Google (RetryInfo.retryDelay, ex. "37s"), s'il est donné."""
        match = re.search(r"retryDelay['\"]?\s*[:=]\s*['\"]?(\d+(?:\.\d+)?)s", str(getattr(err, "details", "")) + str(err))
        return float(match.group(1)) if match else None

    @staticmethod
    def _is_daily_quota(err: Exception) -> bool:
        text = str(getattr(err, "details", "")) + str(err)
        return bool(re.search(r"PerDay", text))

    async def generate(self, **kwargs: Any) -> Any:
        from google.genai import errors

        attempt = 0
        while True:
            await self._pace()
            try:
                self.calls += 1
                return await self.client.aio.models.generate_content(**kwargs)
            except errors.APIError as err:
                code = getattr(err, "code", None)
                if code == 429 and self._is_daily_quota(err):
                    raise DailyQuotaExhausted(str(err)) from err
                if code not in (429, 500, 502, 503, 504) or attempt >= self.max_retries:
                    raise
                attempt += 1
                delay = self._retry_delay(err) or min(60.0, 5.0 * 2 ** (attempt - 1))
                delay += 1.0
                print(f"  ! {code} {getattr(err, 'status', '')} : pause de {delay:.0f} s "
                      f"(tentative {attempt}/{self.max_retries})", flush=True)
                await asyncio.sleep(delay)


async def run_without_mcp(caller: GeminiCaller, model: str, case: dict[str, str]) -> tuple[str, int]:
    from google.genai import types

    response = await caller.generate(
        model=model,
        contents=f"{case['instruction']}\nInput: {case['input']}",
        config=types.GenerateContentConfig(temperature=0.0),
    )
    return (response.text or "").strip(), 0


async def run_with_mcp(
    caller: GeminiCaller, mcp_client: Client, gemini_tools: list[Any], model: str, case: dict[str, str]
) -> tuple[str, int]:
    from google.genai import types

    tool_calls = 0
    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=f"{case['instruction']}\nInput: {case['input']}")],
        )
    ]
    response = None
    for _ in range(6):
        response = await caller.generate(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_WITH_TOOLS, tools=gemini_tools, temperature=0.0
            ),
        )
        content = response.candidates[0].content if response.candidates else None
        if not content or not content.parts:
            break
        contents.append(content)
        fn_calls = [p.function_call for p in content.parts if p.function_call]
        if not fn_calls:
            break
        parts = []
        for fn in fn_calls:
            tool_calls += 1
            payload = _extract_mcp_payload(await mcp_client.call_tool(fn.name, dict(fn.args or {})))
            parts.append(types.Part.from_function_response(name=fn.name, response=payload))
        contents.append(types.Content(role="user", parts=parts))
    return ((response.text if response else "") or "").strip(), tool_calls


async def run_tools_only(mcp_client: Client, case: dict[str, str]) -> tuple[str, int]:
    """Mode --dry-run : aucun LLM. Seulement normalize_orthography sur l'entrée.
    Mesure ce que les outils déterministes font seuls (aucune réponse imposée)."""
    mode = "form" if case["task"] == "tones" else "text"
    payload = _extract_mcp_payload(
        await mcp_client.call_tool(
            "normalize_orthography", {"text": case["input"], "language": LANGUAGE, "mode": mode}
        )
    )
    return payload.get("normalized_text", case["input"]), 1


def _summary(rows: list[dict[str, Any]], task: str) -> dict[str, Any]:
    sel = [r for r in rows if r["task"] == task]
    if not sel:
        return {}
    n = len(sel)

    def avg(key: str) -> float:
        return round(sum(r[key]["char_accuracy"] for r in sel) / n, 2)

    def pct(key: str, field: str) -> float:
        return round(100 * sum(r[key][field] for r in sel) / n, 1)

    return {
        "cases": n,
        "char_accuracy": {"baseline": avg("baseline"), "with_mcp": avg("with_mcp")},
        "exact": {"baseline": pct("baseline", "exact"), "with_mcp": pct("with_mcp", "exact")},
        "valid": {"baseline": pct("baseline", "valid"), "with_mcp": pct("with_mcp", "valid")},
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true",
                        help="Sans LLM : entrée brute vs. outils seuls (normalize_orthography).")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Modèle Gemini.")
    parser.add_argument("--mcp-url", default=MCP_URL, help="Point d'accès MCP (Streamable HTTP).")
    parser.add_argument("--limit", type=int, default=None, help="Nombre de phrases Iga Jama.")
    parser.add_argument("--task", choices=["letters", "tones", "all"], default="all")
    parser.add_argument("--rpm", type=float, default=DEFAULT_RPM,
                        help="Appels Gemini maximum par minute (quota gratuit : 15). 0 = sans pause.")
    parser.add_argument("--max-retries", type=int, default=6,
                        help="Nouvelles tentatives par appel après une erreur 429 ou 5xx.")
    parser.add_argument("--resume", action="store_true",
                        help="Reprendre : garder les cas déjà enregistrés pour ce modèle et faire les autres.")
    args = parser.parse_args()

    cases: list[dict[str, str]] = []
    if args.task in {"letters", "all"}:
        cases += load_letter_cases(args.limit)
    if args.task in {"tones", "all"}:
        cases += load_tone_cases()

    genai_client = None
    caller = None
    if not args.dry_run:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY manquante (ou utilisez --dry-run).")
        from google import genai

        genai_client = genai.Client(api_key=api_key)
        caller = GeminiCaller(genai_client, args.rpm, args.max_retries)

    mode_label = "dry-run (no LLM)" if args.dry_run else args.model
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS_DIR / ("dry_run_results.json" if args.dry_run else "latest_results.json")

    rows: list[dict[str, Any]] = []
    if args.resume and out_path.exists():
        previous = json.loads(out_path.read_text(encoding="utf-8"))
        if previous.get("mode") == mode_label:
            wanted = {(c["task"], c["id"]) for c in cases}
            rows = [r for r in previous.get("rows", []) if (r["task"], r["id"]) in wanted]
            print(f"Reprise : {len(rows)} cas déjà faits dans {out_path.name}")
        else:
            print(f"Reprise ignorée : {out_path.name} contient un autre modèle ({previous.get('mode')}).")
    done = {(r["task"], r["id"]) for r in rows}

    def save(complete: bool) -> dict[str, Any]:
        summary = {t: _summary(rows, t) for t in ("letters", "tones") if _summary(rows, t)}
        out_path.write_text(
            json.dumps({"mode": mode_label, "complete": complete, "cases_planned": len(cases),
                        "summary": summary, "rows": rows}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return summary

    stopped: str | None = None
    async with Client(args.mcp_url) as mcp_client:
        gemini_tools = None
        if genai_client is not None:
            gemini_tools = _mcp_tools_to_gemini_declarations(await mcp_client.list_tools())
        print(f"Connected to {args.mcp_url} | {len(cases)} cases | mode={mode_label}"
              + (f" | max {args.rpm:g} calls/min" if caller and args.rpm > 0 else "") + "\n")

        for case in cases:
            if (case["task"], case["id"]) in done:
                continue
            try:
                if caller is None:
                    base_out, _ = case["input"], 0
                    mcp_out, calls = await run_tools_only(mcp_client, case)
                else:
                    base_out, _ = await run_without_mcp(caller, args.model, case)
                    mcp_out, calls = await run_with_mcp(
                        caller, mcp_client, gemini_tools, args.model, case
                    )
            except DailyQuotaExhausted:
                stopped = "quota quotidien Gemini épuisé"
                break
            except Exception as err:  # noqa: BLE001 - on garde les cas déjà faits
                stopped = f"{type(err).__name__}: {str(err)[:300]}"
                break
            row = {
                "task": case["task"], "id": case["id"], "source": case["source"],
                "input": case["input"], "reference": case["reference"],
                "baseline_out": base_out, "with_mcp_out": mcp_out, "mcp_calls": calls,
                "baseline": score_output(case, base_out), "with_mcp": score_output(case, mcp_out),
            }
            rows.append(row)
            save(complete=False)
            print(f"{row['id']:<6} {row['task']:<7} base {row['baseline']['char_accuracy']:>6.1f}% "
                  f"| mcp {row['with_mcp']['char_accuracy']:>6.1f}% | calls {calls}")

    summary = save(complete=stopped is None)
    if stopped:
        print(f"\nArrêt après {len(rows)}/{len(cases)} cas : {stopped}")
        print("Les cas faits sont enregistrés. Relancez la même commande avec --resume pour continuer.")
    baseline_label = "raw input" if args.dry_run else "LLM without MCP"
    mcp_label = "tools only" if args.dry_run else "LLM with MCP"
    print(f"\nSummary ({baseline_label} → {mcp_label}):")
    for task, s in summary.items():
        print(f"  {task:<7} n={s['cases']:<4} char accuracy {s['char_accuracy']['baseline']}% → "
              f"{s['char_accuracy']['with_mcp']}% | exact {s['exact']['baseline']}% → "
              f"{s['exact']['with_mcp']}% | valid {s['valid']['baseline']}% → {s['valid']['with_mcp']}%")

    print(f"\nSaved detailed results to {out_path}")
    if stopped:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
