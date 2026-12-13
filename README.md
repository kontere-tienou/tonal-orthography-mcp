# tonal-orthography-mcp

Serveur **MCP** (Model Context Protocol) qui donne à n'importe quel agent IA des outils
**déterministes** pour écrire juste les langues tonales africaines : lettres, tons,
syllabes, et audit d'un texte généré.

- **Konabéré (Kʋnabɩrɩ, ISO 639-3 `bbo`)** : règles alignées sur **DANÈ**, la base de
  connaissance communautaire du konabéré (`packages/konabere`, ADR 0003). Les cas de test
  sont partagés avec DANÈ (`tests/data/dane_cases.json`) : même verdict que son paquet
  TypeScript et sa contrainte SQL.
- **Bambara, fongbe** : packs de règles **expérimentaux**.

## Outils MCP

| Tool | Entrée | Sortie | Usage |
|---|---|---|---|
| `normalize_orthography` | `text`, `language`, `mode` | `normalized_text`, `replacements_applied`, `input_shortcuts_applied` | NFC, lettres sosies (`ı` → `ɩ`, `υ` → `ʋ`, `ε` → `ɛ`) et, pour le konabéré, raccourcis de saisie DANÈ sur une forme isolée (`hu'-n` → `húún`) |
| `validate_characters` | `text`, `language`, `mode` | `is_valid`, `issues[]` | Vérifie chaque lettre et chaque ton (position et raison de chaque erreur). `mode="text"` pour des phrases, `mode="form"` pour une forme de dictionnaire stricte |
| `segment_syllables` | `text`, `language` | `words[].syllables`, `hyphenated` | Découpe en syllabes sans casser les digraphes (`gb`, `kp`, `ŋm`) ni les tons (`ŋmɛ́nɩ` → `ŋmɛ́-nɩ`) |
| `audit_tonal_consistency` | `source_text`, `generated_text`, `language` | `tonal_preservation_score`, `tonal_drifts[]`, `missing_words[]`, `extra_words[]` | Compare les tons voyelle par voyelle avec une référence (`húún` vs `huun` → 2 tons hauts perdus) |

### Convention konabéré (DANÈ)

`á` ton haut, `à` ton bas, **rien = ton moyen**, `ǎ` / `â` contours ; chaque voyelle d'une
voyelle longue porte son ton (`sàa`). Pas de tilde ni de macron. Saisie au clavier, juste
après une voyelle : `'` haut, `` ` `` bas, `-` voyelle tirée. Après une consonne, `'` est une
apostrophe d'élision (`n'a`) ; dans une phrase, les apostrophes ne sont jamais converties.

## Installation

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev,benchmark]"
```

Sous Linux et macOS : `source .venv/bin/activate`.

## Démarrage et tests

```console
python -m src.server            # point d'accès MCP : http://127.0.0.1:8000/mcp
python -m pytest                # tests unitaires + appels MCP en mémoire
python scripts/smoke_test.py    # contre le serveur lancé
```

## Benchmark

Le même modèle (Gemini 2.5 Flash par défaut), avec et sans les outils, sur des données réelles :

- **letters** : 164 proverbes et devinettes attestés du recueil d'Iga Jama, « Dayɩlɛɛ kɩnɩ
  Kuuro yɩra paasinii » (Tansila), **CC BY 4.0**, dégradés automatiquement en ASCII
  (`ɩ` → `i`, `ʋ` → `u`…) ; le modèle doit restaurer l'orthographe.
- **tones** : les cas de saisie DANÈ (`hu'-n` → `húún`).

```console
GEMINI_API_KEY=... python benchmark/tonal_benchmark.py --limit 40
python benchmark/tonal_benchmark.py --dry-run    # outils seuls, sans LLM
```

Le mode `--dry-run` ne simule pas de réponse : il compare l'entrée brute à la sortie de
`normalize_orthography`. Les résultats vont dans `benchmark/results/`.

Avec une clé gratuite, le script reste sous le quota : au plus 12 appels Gemini par minute
(`--rpm`), attente du délai demandé par Google après une erreur 429 (`--max-retries`), et
résultats enregistrés après chaque cas. Si le quota du jour est épuisé, relancez la même
commande plus tard avec `--resume`. Le modèle se change avec `--model`.

## Ajouter une langue

Un fichier `rules/<langue>.json` (voir `rules/lang.json`) : alphabet, voyelles, digraphes,
diacritiques permis, fallbacks ASCII, motifs syllabiques ; en option `tone_convention`,
`input_shortcuts`, `confusables` et `diacritic_advice` (voir `rules/konabere.json`).
À écrire avec des locuteurs de la langue.
