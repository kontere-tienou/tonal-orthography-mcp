# 🗺️ Feuille de route — tonal-orthography-mcp

**Objectif :** donner à n'importe quel agent IA (Claude, Gemini, Codex, Cursor…) des outils
déterministes pour écrire juste les langues tonales africaines, et le prouver.

**Place dans l'écosystème :**

```text
KURUKAN       vision : infrastructure de données, connaissances et contexte pour l'IA en Afrique (en conception)
  ├── DANÈ    référence communautaire du konabéré ; autorité du pack konabere.json
  └── tonal-orthography-mcp
              outil générique, un pack de règles par langue ; chaque réponse porte sa provenance
```

Le MCP vérifie la **forme écrite** (lettres, tons, syllabes), pas la vérité du contenu :
une sortie validée par l'outil n'est pas une connaissance validée.

---

## ✅ Phase 0 — Bootstrap (terminé)

- Serveur FastMCP en Streamable HTTP, testé avec MCP Inspector et Codex CLI.
- Tokenisation et validation Unicode corrigées (marques combinantes, clusters NFD).

## ✅ Phase 1 — Robustesse (terminé)

- Gestion d'erreurs (langue inconnue, taille maximale).
- Audit tonal aligné par similarité, mots manquants et surnuméraires.
- Packaging (`pyproject.toml`), README, smoke test.

## ✅ Phase 2 — Alignement sur DANÈ (terminé, déc. 2026)

- `rules/konabere.json` suit la convention DANÈ : 30 lettres (ɩ, ʋ, ŋm), tons á / à / ǎ / â,
  ton moyen sans marque, ni tilde ni macron, lettres sosies (ı → ɩ).
- Raccourcis de saisie DANÈ sur les formes isolées (`hu'-n` → `húún`).
- `validate_characters` en mode `text` (phrases) et `form` (même verdict que DANÈ).
- Audit des tons voyelle par voyelle.
- Cas de test partagés avec DANÈ (`tests/data/dane_cases.json`) ; 164 phrases attestées
  d'Iga Jama (CC BY 4.0) validées sans erreur.
- Benchmark refait sur données réelles ; `--dry-run` honnête.
- Provenance dans chaque réponse : outil, version, pack de règles et sa source.

## 🚧 Phase 3 — Soumission AGENT STACK 48 (13 déc. 2026, 15h00 GMT)

- [ ] Fusionner `feat/dane-alignment` dans `main`.
- [ ] Lancer le benchmark Gemini 2.5 Flash avec et sans MCP ; publier `benchmark/results/`.
- [ ] Ajouter une `LICENSE`.
- [ ] Fiche lablab : description, technologies, vidéo, slides (PDF), lien du dépôt.

## 🔜 Phase 4 — Qualité et intégration continue

- [ ] GitHub Actions : `pytest`, `ruff`, `mypy`, smoke test avec serveur en arrière-plan.
- [ ] Synchronisation automatique des cas de test avec DANÈ (détecter toute divergence).
- [ ] Transport stdio en plus de Streamable HTTP.
- [ ] Règles contextuelles (fongbe : apostrophe de ton vs fallback `o'`).

## 🔜 Phase 5 — Konabéré avec DANÈ

- [ ] Benchmark tonal sur des mots **validés par un locuteur** dans DANÈ (quand ils existent).
- [ ] Le portail de collecte de DANÈ vérifie les saisies via le MCP.
- [ ] Outil `suggest_corrections` (à partir du lexique DANÈ, ɛ ≠ e, ɩ ≠ i jamais confondues).
- [ ] Points ouverts de la convention (ton sur ŋ final, downstep, tons dans les phrases),
      après décision de l'atelier des locuteurs.

## 🔮 Phase 6 — Première brique de KURUKAN

- [ ] Réponses conformes au modèle KURUKAN : TRANSFORMATION (normalisation, segmentation),
      DERIVED DATA (le texte normalisé ne remplace jamais l'original), VERIFICATION (validation, audit).
- [ ] Bambara (bamanankan) : passer le pack d'expérimental à validé, avec des locuteurs et
      une source de référence (cas d'étude KURUKAN).
- [ ] Autres langues tonales, chacune avec son autorité (communauté, institution) déclarée
      dans le pack.

## 🔮 Phase 7 — Distribution

- [ ] PyPI (`pip install tonal-orthography-mcp`) et registre MCP.
- [ ] Petit éditeur web qui surligne les erreurs en temps réel.
- [ ] `CONTRIBUTING.md` : comment ajouter une langue avec ses locuteurs.

---

## 📊 Tableau de bord

| Phase | Statut | Tests |
|---|---|---|
| 0–1 Bootstrap, robustesse | ✅ | — |
| 2 Alignement DANÈ | ✅ | 60 passent |
| 3 Soumission hackathon | 🚧 | — |
| 4 Qualité / CI | 🔜 | — |
| 5 Konabéré avec DANÈ | 🔜 | — |
| 6 Brique KURUKAN | 🔮 | — |
| 7 Distribution | 🔮 | — |
