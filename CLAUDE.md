# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A data-curation project, not a traditional app: an LLM-assisted pipeline that turns PDF scans of *Uplink* (NICAR's newsletter, 1990–2007) into structured JSON, plus a static site that publishes the result. There is no test suite (deliberately deferred) and no linter; the checked-in reports under `reports/` are the verification mechanism. README.md documents the corpus, schema, and pipeline in detail — read it before changing pipeline behavior.

## Setup and commands

Python 3.12+ with `uv` for the pipeline; Node for the site. All Python scripts run via `uv run python src/<script>.py` (they import `pipeline_common` from the same directory, so run them from the repo root exactly like this). All LLM work goes through the `llm` library; Anthropic is the default, every script takes `--model` for a local Ollama model, and `--batch` on extraction scripts uses the Batches API.

```bash
uv sync                                # install deps (add --group local for Ollama)
uv run llm keys set anthropic          # one-time API key setup

uv run python src/report.py            # validate corpus; rewrites reports/report.md + .json
uv run python src/report.py --check    # same, but exits nonzero on drift (CI-style gate)
uv run python src/extract_articles.py --from-report   # re-extract issues the report flags
uv run python src/extract_articles.py --all --repair --batch  # fix individual bad articles in place
uv run python src/summarize_unmatched.py && uv run python src/extract_metadata.py
uv run python src/normalize_technologies.py --check   # exits nonzero if tags drifted from vocabulary

node docs/src/mint-ids.mjs             # idempotent: give any new article a permanent id
cd docs && npm install && npm run build  # build the static site into docs/build/
npm run dev                            # (in docs/) build, then serve at localhost:8000/uplink/
node docs/src/author-candidates.mjs    # list bylines that may need an entry in data/author_aliases.json
```

`.github/workflows/build.yml` rebuilds and deploys the site to GitHub Pages on every push to `main` — it only runs the docs build, never the Python pipeline.

## Architecture

Four data layers, each derived from the previous:

```
pdfs/  →  text/  →  issues/  →  docs/build/
scans    OCR       curated      published site
         text      JSON         + JSON exports
```

The directionality matters: `issues/*.json` is the canonical dataset, and scripts further left *regenerate* layers, while scripts further right *consume* it. Most `text/*.txt` files predate the current OCR pass and lack `Page N` markers — `pipeline_common.parse_text_pages()` treats those as a single page, so per-page provenance exists only for re-extracted issues. (`work/`, `pdfs/`, and `text/` are gitignored or expendable; `issues/` and `data/` are the artifacts that matter.)

**Pipeline scripts (`src/`)** are independent stage executables sharing `pipeline_common.py` (path constants, text parsing, continuation-fragment detection). Trust is established by comparison, not by the model: `fidelity.py` scores each stored article against its OCR source using 5-word-phrase support/omission/jump-cut metrics, and that score backs three things at once — the `provenance.verified` flag, `--repair`'s accept/reject decision (a repair is kept only if it recovers more source wording without absorbing a neighbor), and the report's mismatch sections. When editing extraction prompts or repair logic, keep the invariant that *wording must match the source*, not merely look complete.

**Site build (`docs/`)** is a linear Node pipeline (`build.mjs`): consolidate `issues/*.json` → assign topics (prefers the JSON's own `topics`/`technologies`, falls back to keyword rules in `topics.mjs`) → TF-IDF similarity (`natural`) → split bylines into people (`authors.mjs`, `data/author_aliases.json`) → `aggregate.mjs`, one `site` object of per-year counts that every template reads → JSON exports and per-year text files for the term tracker → render templates. It re-applies technology normalization defensively, so the build stays correct even if an issue file drifts. `docs/static/js/charts.js` and `terms.js` run in both Node and the browser, so keep them free of DOM and Node APIs. Chart data is internal to the pages; the published exports deliberately don't include derived trend datasets.

## Corpus invariants (breaking these breaks downstream consumers)

- **Article IDs are permanent.** Minted once by `docs/src/mint-ids.mjs` (slugs must match `consolidate.mjs`'s `makeSlug`, since the site derives URLs the same way) and never regenerated — headline corrections and re-extraction keep the id. When re-extracting an article, preserve its existing `id`, `summary`, and `keywords`; `extract_articles.py --repair` and the assemble step already do this by matching on headline.
- **JSON formatting is load-bearing.** Files in `issues/` are written by Python's `json.dumps(data, indent=2, ensure_ascii=True)` plus a trailing newline, and `mint-ids.mjs` deliberately byte-matches that format — any edit that rewrites a file in a different serialization produces a repo-wide noisy diff. Hand-edit sparingly; when writing JSON from new code, match that exact format.
- **Canonical technology names never change.** `data/technologies.json` feeds the metadata-enrichment prompt, so renaming a canonical entry (e.g. `modem/BBS`) changes what the model is asked to tag. The curation loop is `normalize_technologies.py --dump` → edit `data/technology_aliases.json` → `--apply` → `--check`; new canonical names get *added*, variants get aliased, nothing gets renamed.
- **Duplicate-looking items are intentional.** Items that appear both standalone and inside a larger column (mostly "Bits, Bytes and Barks" entries and sidebars) are kept in both places — removing a copy shifts page addresses. Don't "dedupe" them, and note that word/technology counts include them twice when analyzing trends.
- **Checked-in reports are the diff-based progress tracker.** `src/report.py` and `src/truncation_audit.py` rewrite `reports/report.md` and `reports/truncation_audit.md` in place; re-run the relevant one after any pipeline step that changes `issues/` so the commit shows what changed.
- **Schema v2 with v1 tolerance.** All issues are on v2 (README documents the shape), but `report.py` and the site build still accept the older v1 fields — new code that reads `issues/*.json` should do the same rather than assuming v2 fields exist.
