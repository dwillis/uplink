# Uplink

An archive of **Uplink**, the newsletter of the National Institute for Computer-Assisted Reporting (NICAR), published from October 1990 through March 2007: 145 issues and roughly 1,920 articles, each with headline, full text, byline, affiliation, summary, keywords, topics, and technologies mentioned. Run `uv run python src/report.py` for current, exact numbers and any outstanding data-quality issues (`reports/report.md` is checked in and updated on each run).

## Repository structure

```
pdfs/       Original PDF scans of each newsletter issue
text/       Extracted plain text (one file per issue)
issues/     Structured JSON (one file per issue, containing all articles)
src/        Processing scripts
docs/       Static site generator
data/       Shared reference data (topic taxonomy, technology vocabulary, author aliases, schedule notes)
reports/    Generated validation report (reports/report.md, checked in)
work/       Intermediate re-extraction artifacts (gitignored, safe to delete)
```

## Issue JSON schema (v2)

Each file in `issues/` follows this format:

```json
{
  "schema_version": 2,
  "year": 1990,
  "month": "October",
  "articles": [
    {
      "id": "1990-october-ghostbusting-in-east-st-louis",
      "headline": "Ghostbusting in East St. Louis",
      "kicker": "",
      "author_name": "George Landau",
      "author_title": "Computer-assisted reporting specialist",
      "affiliation": "St. Louis Post-Dispatch",
      "full_text": "A man named Admiral Wherry...",
      "summary": "George Landau and Tim Novak investigated voter fraud...",
      "keywords": ["voter fraud", "East St. Louis", "computer-assisted reporting"],
      "topics": ["Crime & Justice", "Investigative Methods"],
      "technologies": ["Access"],
      "provenance": {"extracted_by": "anthropic/claude-sonnet-4-6", "extracted_at": "2026-07-05", "verified": true}
    }
  ]
}
```

`author_title` is a job title only; `affiliation` is the publication or organization. `id` is the article's permanent identifier: minted once by `node docs/src/mint-ids.mjs` (from the same slug logic the site uses) and never regenerated, so it survives headline corrections and re-extraction. All 145 issues are on schema v2 as of this pipeline rework; `src/report.py` and the site build also tolerate the older v1 shape (no `schema_version`, `author_title` sometimes holding an affiliation, no `topics`/`technologies`) in case of future partial re-extraction.

## Data exports

The site build publishes the corpus as JSON, documented at [dwillis.github.io/uplink/data.html](https://dwillis.github.io/uplink/data.html):

- [`data/uplink-articles.json`](https://dwillis.github.io/uplink/data/uplink-articles.json) — every article in one file (~8 MB), full text included.
- `article/{slug}.json` — one file per article next to its HTML page, with related-article links; every article page links to its JSON version.

The `technologies` field is normalized against `data/technologies.json` (canonical vocabulary) and `data/technology_aliases.json` (variant → canonical map), which makes it usable for tracing tool adoption across the corpus's sixteen years — 9-track tapes to spreadsheets to the web to scripting.

## Pipeline

All scripts use the [llm](https://llm.datasette.io/) Python library. Anthropic models are the default; any script's `--model` flag also accepts a local Ollama model name (see "Running against local models" below).

1. **Extract text from PDFs** (`src/extract_pdf_pages.py`): Splits each PDF into individual pages and extracts text page-by-page to avoid LLM output truncation.

2. **Re-extract articles per issue** (`src/extract_articles.py`): Two-stage extraction that replaces the old single-call approach, which silently truncated output on long issues:
   - **Stage A (inventory)**: one small-output call per issue enumerates every article, its byline, and first/last words -- the response is a manifest, not full text, so it can't truncate.
   - **Stage B (extract)**: one call per article reconstructs that article's complete text from its own slice of the issue, verified against the inventory's first/last-word anchors.
   - Existing text is reused only if its wording matches the source, not just because it is long and ends cleanly. The inventory is checked against names signed in the source, so a missed article triggers a second attempt.
   - **Assemble**: merges Stage A + B output into `issues/{stem}.json`, preserving existing `summary`/`keywords` for articles matched by headline.

   - **Repair** (`--repair`): re-extracts, in place, only the articles that fail the source comparison (`src/fidelity.py`), keeping ids and headlines. A new version is accepted only if it recovers more source wording without absorbing a neighbouring article. Articles listed in `data/scan_corrected.json` (id and reason) are never overwritten, by this or by whole-issue re-extraction or `src/recover_orphans.py`: they were corrected from the page scans because the OCR text itself is wrong, so the comparison would favor the bad text. Add `--batch` to use Anthropic's Message Batches API.

   - **Recover** (`src/recover_orphans.py`): finds long passages of source text that no article claims, asks the model which article each belongs to, and re-extracts articles that lost their continuation or were missed entirely.

   - **Check against the page scans** (`src/check_pages.py`): shows a vision model every page of an issue next to the stored text and saves exact find/replace corrections, each with its scan number, in `work/page_checks/` and `reports/page_checks.md`. Nothing in `issues/` changes until `--apply`, which holds back large removals and added text the OCR doesn't support. Use it for articles that `src/fidelity.py` flags, since that check can't tell lost text from bad OCR.
   - **Review held edits** (`src/review_page_checks.py --serve`): walks the `HELD` edits from that report in a browser, each marked in place in the full article beside the scan page it cites (double-click, pinch or `+`/`-` to zoom, drag to move), and records accept/reject/skip to `work/review/decisions.jsonl`. `--finish` then prints one `check_pages.py --apply ... --include-held` command for the accepted articles and drops the rejected edits from the check files.

3. **Backfill missing summaries** (`src/summarize_unmatched.py`): Finds articles that lack a summary or keywords and generates them.

4. **Enrich metadata** (`src/extract_metadata.py`): Splits `affiliation` from `author_title`, and assigns `topics` (from the shared taxonomy in `data/taxonomy.json`) and `technologies` (era-specific software/hardware/formats). `--add-technologies` re-reads long articles in full through the batch API and only adds tags whose name appears in the text; run `normalize_technologies.py --apply` afterwards.

5. **Validate** (`src/report.py`): Cross-checks `pdfs/` / `text/` / `issues/` coverage, estimates how much of each issue's text made it into the JSON, flags likely truncation, checks the publication schedule for gaps, and reports metadata fill rates. Re-run after any pipeline step; `reports/report.md` is checked in so `git diff` shows progress.

### Running the pipeline

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/):

```bash
# Install dependencies
uv sync

# Configure your Anthropic API key for the llm library
uv run llm keys set anthropic

# Extract text from PDFs (only processes missing files)
uv run python src/extract_pdf_pages.py --missing

# Re-extract issues flagged red/yellow in the report (or --all, or explicit stems)
uv run python src/extract_articles.py --from-report

# Re-extract individual articles that are abridged, paraphrased or cut at a page jump
uv run python src/extract_articles.py --all --repair --batch

# Recover continuations and whole articles that no stored article claims
uv run python src/recover_orphans.py

# Check flagged articles against the page scans: estimate, check, read the report, apply
uv run python src/check_pages.py --flagged --dry-run
uv run python src/check_pages.py --flagged
uv run python src/check_pages.py --apply

# Backfill any missing summaries for newly recovered articles
uv run python src/summarize_unmatched.py

# Enrich with affiliation/topics/technologies
uv run python src/extract_metadata.py

# Verify technology tags are still normalized (see Utility scripts)
uv run python src/normalize_technologies.py --check

# Re-check
uv run python src/report.py --check
```

### Running against local models

Install the optional dependency group once: `uv sync --group local` (adds `llm-ollama`). Every script above accepts `--model <name>` with any locally pulled Ollama model, e.g. `--model qwen3.5:35b` for text stages (extraction, metadata) -- no code changes needed, since `llm.get_model()` resolves either provider.

Ollama vision models are useful specifically for page-image work, not the text stages above:
- `uv run python src/report.py --vision-spotcheck 5 --vision-model qwen2.5vl` -- re-OCRs random pages locally and reports how much they drift from the stored text, as a free sanity check on the original OCR pass.
- `uv run python src/extract_pdf_pages.py 2001_07 --pages 3,7 --images --model qwen3-vl:8b --merge` -- re-OCRs specific suspect pages and splices the result back into `text/{stem}.txt`. Splicing requires that file to already have `Page N` markers; most don't (see "Data quality"), so without `--merge` this just prints the re-extracted text.

Expect local vision models to underperform Claude on these dense two-column 1990s-2000s scans -- use them for spot-checks and gap-filling, not as the default OCR path.

### Rejoining split words

`src/join_split_words.py` repairs words stored with their line-end hyphen ("jour- nalists"), using the corpus's own vocabulary to choose between "journalists", "computer-assisted" and a real suspended hyphen ("small- to medium-sized"). Run it after adding or re-extracting issues: with no flags it previews, `--apply` rewrites `issues/`, and `--check` exits nonzero if any remain. Breaks it can't settle go in `data/split_word_overrides.json`.

### Building the site

```bash
cd docs
npm install
npm run build
```

Output is written to `docs/build/`. The build prefers `topics`/`affiliation`/`technologies` from `issues/*.json` when present, falling back to keyword-based topic assignment for not-yet-enriched articles.

`npm run dev` builds the site and serves it at `http://localhost:8000/uplink/`, the same path it has in production.

The site has an overview with trend charts, pages for every issue, topic and author and for each technology named in three or more articles, and [Explore](https://dwillis.github.io/uplink/explore.html), which charts any word or phrase by year from the full text.

Author pages come from `author_name`, split into individual people at build time; `issues/*.json` keeps the byline as printed. `data/author_aliases.json` merges name variants (`"Andrew Lehren": "Andy Lehren"`), splits bylines the parser can't (`["Name A", "Name B"]`), and drops bylines that aren't people (`""`). After adding issues, run `node docs/src/author-candidates.mjs` to list names that may need an alias.

## Data quality

Run `uv run python src/report.py` for current numbers. As of this pipeline rework, most `text/*.txt` files came from an earlier alternate OCR pass and don't retain page markers, so per-page provenance is only available for issues re-extracted with the current `extract_pdf_pages.py`. Known suspect gaps in the publication schedule (not yet confirmed as genuinely unpublished) are listed in the report; confirmed non-publications go in `data/schedule_notes.json`.

The report's truncation flags are heuristics on the stored text alone, so they can't tell a genuinely short calendar item from an extraction cut. `uv run python src/truncation_audit.py` verifies each flagged article against its issue's OCR source (`text/*.txt`), measures roughly how much source text follows the cut, and writes `reports/truncation_audit.md` (checked in): a re-extraction worklist of confirmed truncations, separated from false alarms and ambiguous cases with evidence snippets for each.

`provenance.verified` means the stored wording holds up against the OCR source: at least 70% of the article's 5-word phrases occur there, it skips no large unclaimed passages, and it doesn't stop at a "continued on page" line. It is an automated estimate, not a human check; interleaved columns and ads cause some false alarms, and it can't detect errors in the OCR itself. `uv run python src/extract_articles.py --all --refresh-verified` recomputes it.

## Utility scripts

- `src/normalize_technologies.py` — Keeps the `technologies` field normalized against `data/technology_aliases.json`: `--dump` writes `reports/technology_variants.csv` for curation, `--apply` rewrites `issues/*.json`, `--check` exits nonzero on drift.
- `src/fidelity.py` — The source comparison behind `verified`, `--repair` and two sections of the report: articles that don't match their source, and names signed in the source but credited nowhere.
- `src/truncation_audit.py` — Measures the report's possibly-truncated flags against each issue's OCR source (`text/*.txt`) and writes `reports/truncation_audit.md` (checked in): confirmed truncations as a re-extraction worklist with estimated missing text, plus false-alarm and ambiguous lists with evidence snippets. `--all` audits every article, `--issue 2006_11` prints JSON detail.
- `docs/src/mint-ids.mjs` — Mints the permanent `id` for any article that lacks one (idempotent; existing ids are never touched): `node docs/src/mint-ids.mjs`.
- `src/clean.py` — Flattens `issues/*.json` into a single-file format (`issues/cleaned_stories.json`, gitignored) for an external "Beat Book" pipeline: `uv run python src/clean.py issues/`.
