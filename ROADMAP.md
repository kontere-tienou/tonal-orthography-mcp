# 🗺️ Feuille de route — tonal-orthography-mcp

**Objectif :** Fournir un serveur MCP robuste pour la normalisation, validation, segmentation et audit tonal des langues africaines à écriture latine (konabéré, bambara, etc.), utilisable par n'importe quel agent IA (Codex, Claude Desktop, Cursor...).

---

## ✅ Phase 0 — Bootstrap & Corrections Critiques (Terminé)

_Cette phase a permis de faire fonctionner le projet de zéro, en résolvant les blocages d'environnement et les bugs logiques majeurs._

- [x] **Environnement & Venv**
  - Résolution du blocage `pytest` non reconnu (utilisation de `python -m pytest`).
  - Prise de conscience du faux positif d'activation du venv.
  - Résolution de l'erreur `ModuleNotFoundError: No module named 'src'` (via `python -m src.server`).

- [x] **Corrections Logiques (Bugs révélés par les tests)**
  - **Bug 1 (Tokenisation Unicode)** : La regex `\w+` coupait les mots sur les accents combinants (ex: `ɔ̀`). Corrigé avec `_WORD_RE` incluant les plages U+0300–U+036F.
  - **Bug 2 (Validation Unicode)** : La validation caractère par caractère rejetait les clusters (lettre + accent combinant). Corrigé en itérant sur les clusters NFD complets.

- [x] **Validation de l'intégration**
  - Serveur FastMCP lancé en HTTP (`http://127.0.0.1:8000/mcp`).
  - Connexion réussie avec MCP Inspector (Streamable HTTP).
  - Connexion réussie avec Codex CLI (appels automatiques des tools).

---

## ✅ Phase 1 — Robustesse & Qualité de l'Audit (Terminé)

_Cette phase visait à sécuriser le code existant et à améliorer la pertinence linguistique des réponses._

- [x] **Tests de non-régression** (dans `tests/test_engine.py`)
  - 10 tests au total (4 fonctionnels + 6 de non-régression).
  - Couverture des limites de taille (`MAX_TEXT_LEN`) et des langues inconnues.

- [x] **Gestion d'erreurs**
  - Message d'erreur explicite pour les langues non supportées.
  - Limite de taille (50 000 caractères) vérifiée dans chaque fonction pour éviter les timeouts.

- [x] **Amélioration de `audit_tonal_consistency`**
  - Alignement des mots par similarité (`SequenceMatcher`) au lieu d'un simple index, tolérant aux variations d'ordre.
  - Identification précise des tons perdus (`expected_tones`, `actual_tones`, `lost_tones` → `["haut", "bas", ...]`).
  - Détection des mots manquants (`missing_words`) et surnuméraires (`extra_words`).

- [x] **Packaging & Documentation**
  - Création de `pyproject.toml` (installation éditable, dépendances de dev).
  - Création du `README.md` (installation, lancement, exemples d'appels, ajout de langue).
  - Création du script de smoke test (`scripts/smoke_test.py`).

---

## 🚧 Phase 2 — Industrialisation & Intégration Continue (À faire)

_Objectif : Rendre le projet maintenable sur le long terme et intégrable dans des pipelines de développement._

- [ ] **CI / CD (GitHub Actions)**
  - Créer `.github/workflows/ci.yml`.
  - Lancer `pytest`, `ruff check`, et `mypy` sur chaque push/PR.
  - Matrice de test (Python 3.11, 3.12).

- [ ] **Qualité du code**
  - Formater le code avec `ruff format`.
  - Vérifier les types avec `mypy` (corriger les éventuelles erreurs).
  - Ajouter des docstrings complètes sur toutes les fonctions publiques.

- [ ] **Smoke test automatisé**
  - Intégrer `scripts/smoke_test.py` dans le workflow CI (démarrer le serveur en arrière-plan, exécuter le test, arrêter le serveur).

---

## 🚀 Phase 3 — Extensibilité & Richesse Fonctionnelle (À faire)

_Objectif : Passer d'un outil spécifique au konabéré à une plateforme généraliste pour les langues tonales africaines._

- [ ] **Multi-langues**
  - Créer `rules/bambara.json` (ou autre langue cible).
  - Documenter le schéma JSON des règles (alphabet, digraphes, tons, fallbacks).
  - Tester que le serveur charge plusieurs langues sans conflit.

- [ ] **Nouveaux Tools MCP**
  - `detect_language(text)` : Détection automatique de la langue en fonction des caractères.
  - `compare_orthographies(text_a, text_b, language)` : Diff plus fin que l'audit tonal (par exemple, orthographe vs phonétique).
  - `suggest_corrections(text, language)` : Suggestions de correction basées sur les règles d'alphabet et de fallbacks.
  - `export_to_ipa(text, language)` : Conversion vers l'Alphabet Phonétique International (si les correspondances sont connues).

- [ ] **Amélioration de la segmentation syllabique**
  - Gérer les diphtongues complexes (`ai`, `au`, `ei`, `ou`).
  - Gérer les groupes consonantiques non standards.
  - Gérer les nasales syllabiques (`m̩`, `n̩`).
  - Option de style de syllabation (`cv`, `cvc`, `maximal_onset`).

- [ ] **Normalisation contextuelle**
  - Permettre des règles de remplacement qui dépendent du contexte (début de mot, fin de mot, entre voyelles).
  - Trier les règles de manière déterministe en cas d'égalité de longueur.

---

## 🔮 Phase 4 — Distribution & Collaboration (Vision)

_Objectif : Permettre à d'autres développeurs ou linguistes d'utiliser et de contribuer au projet._

- [ ] **Publication**
  - Publier sur PyPI (`pip install tonal-orthography-mcp`).
  - Publier sur le registre MCP (si un registre officiel existe).
  - Ajouter un `LICENSE` (MIT ou CC-BY-SA).

- [ ] **Interface Utilisateur**
  - Créer un petit frontend web (ou CLI) pour tester les tools sans passer par MCP Inspector ou Codex.
  - Ajouter un éditeur avec surlignage des erreurs orthographiques en temps réel (basé sur `validate_characters`).

- [ ] **Communauté**
  - Ouvrir le projet aux contributions (CONTRIBUTING.md).
  - Ajouter des exemples concrets d'utilisation pour les linguistes et les développeurs d'IA.
  - Documenter la procédure d'ajout de nouvelles langues avec des locuteurs natifs.

---

## 📊 Tableau de bord de progression

| Phase                       | Statut     | Tests | Fonctionnalités                |
| --------------------------- | ---------- | ----- | ------------------------------ |
| **Phase 0** (Bootstrap)     | ✅ Terminé | 4/4   | 4 tools de base                |
| **Phase 1** (Robustesse)    | ✅ Terminé | 10/10 | Audit amélioré, packaging, doc |
| **Phase 2** (CI/CD)         | ⏳ À faire | —     | Workflows GitHub               |
| **Phase 3** (Extensibilité) | ⏳ À faire | —     | Multi-langues, nouveaux tools  |
| **Phase 4** (Distribution)  | 🔮 Vision  | —     | PyPI, UI, communauté           |

---

## 🎯 Prochaine action immédiate

**Lancer `python -m pytest -v` et `python scripts/smoke_test.py` pour confirmer que tout est vert, puis attaquer la Phase 2 (CI/CD) avec le workflow GitHub Actions.**
