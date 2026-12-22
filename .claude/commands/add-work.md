---
description: Research one or more creators, labs or works for More than Human Inspire, add them (bilingual, classified, with paper / video / images), rebuild the site and catalogs, and publish.
argument-hint: <name, lab, paper DOI/URL or project URL> [, another …] [--no-push]
---

# Add to More than Human Inspire

Input: `$ARGUMENTS` — one or more people, labs, studios, companies, papers (DOI / arXiv / URL) or project pages, comma-separated. `--no-push` = build and preview locally, do not commit or publish.

The gallery has nine fields in three groups: More-than-Human Design, Animal–Computer Interaction, Human–Nature Interaction (relating to other beings); Bio Design, Biocomputing, Organoid Computing (working with living matter); Eco Art, Speculation & Politics, AI × Nonhuman (culture & futures). Boundary rule: design method/framework → mth; artwork → ecoart; fiction, rights, myth → speculation; AI is the core → ai.
Read `data/SCHEMA.md`, `data/taxonomy.json` and `data/RESEARCH_BRIEF.md` first.

## Steps

1. **Sync.** `git pull --ff-only`.
2. **Identify.** Resolve each input to a creator. `grep -i "<name>" data/creators_index.txt` — if they exist, reuse the id and add only missing works. For a single paper or project, add it under its first author / studio.
   Several inputs → one subagent each, in parallel, each writing its own file.
3. **Research all relevant works** (site, Google Scholar, ACM DL, YouTube / Vimeo, press). For each: paper (DOI, venue, the paper's own title), video, 1–3 images.
   Verify with `python3 tools/check_media.py <url>…`, `--doi <doi>`, `--arxiv <id>`, `--og <page>` (image candidates). Keep only `"ok": true`; check that a DOI's title is the right paper.
4. **Write** `data/raw/add-<creator-id>.json` with creators, works (field / sub / organisms / kind from the taxonomy, English + Chinese text), leads.
4b. **Design theory.** If a new work is a theory paper or book about designing (framework, design space, method stance, critique, ethics), list it in a `data/theory/add-<creator-id>.json` file with its theory areas (see `data/SCHEMA.md`).
4c. **XR.** If a new work is centrally VR, AR or mixed reality (or a paper theorising it) and more-than-human, list it in a `data/xr/add-<creator-id>.json` file with its XR themes (see `data/SCHEMA.md`).
5. **Validate.** `python3 tools/validate.py data/raw/add-<creator-id>.json` until ✓.
6. **Build.** `python3 tools/build_data.py`. New works appear in the Updates tab under today's date; add or extend today's entry in `data/updates.json` (`date, en, zh, note_en, note_zh`) to say what this update is.
   Check `data/dropped.json` (dead media, DOI title mismatches) and fix what is yours.
7. **Preview** (optional): `./serve.sh`, open `http://localhost:8932/#view=works&q=<name>`.
8. **Check duplicates**: `python3 tools/audit_titles.py` — resolve any same-title works that are yours.
9. **Publish** (skip with `--no-push`): `tools/publish.sh "feat(data): add <name> (<n> works)"`
   It validates every batch, rebuilds, refuses to publish if validation fails or works disappeared, then commits and pushes.
   GitHub Pages redeploys https://more-than-human.reality.design in about a minute.
10. **Report**: what was added (counts per field), notable works, what was left out and why, new leads, live URL.
