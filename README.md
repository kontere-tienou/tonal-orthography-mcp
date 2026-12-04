# tonal-orthography-mcp

Serveur **MCP** (Model Context Protocol) pour la normalisation, la validation,
la segmentation syllabique et l'audit de consistance tonale des orthographes
africaines à écriture latine (konabéré, bambara, etc.).

## Outils MCP exposés

| Tool | Entrée | Sortie | Usage |
|---|---|---|---|
| `normalize_orthography` | `text`, `language` | `normalized_text`, `replacements_applied` | Convertit les fallbacks ASCII (`ny` → `ɲ`, `e'` → `ɛ`, `o'` → `ɔ`…) |
| `validate_characters` | `text`, `language` | `is_valid`, `issues[]` | Vérifie que chaque lettre et chaque diacritique appartient à l'alphabet de la langue |
| `segment_syllables` | `text`, `language` | `words[].syllables`, `hyphenated` | Découpe en syllabes en préservant les digraphes (`gb`, `kp`…) et les nasales |
| `audit_tonal_consistency` | `source_text`, `generated_text`, `language` | `tonal_preservation_score`, `tonal_drifts[]`, `missing_words[]`, `extra_words[]` | Détecte les pertes de tons entre une référence et un texte généré |

## Installation

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Sous Linux et macOS, activez l’environnement avec `source .venv/bin/activate`.

## Démarrage et tests

Depuis la racine du dépôt, démarrez le serveur avec `python -m src.server`.
Le point d’accès MCP est `http://127.0.0.1:8000/mcp`.

Dans un autre terminal avec l’environnement activé, exécutez les tests.

```console
python -m pytest
python scripts/smoke_test.py
```
