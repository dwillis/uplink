# Page-check review tool — design

2026-12-27

## Problem

`src/check_pages.py` verifies article text against page scans and writes per-issue
checks to `work/page_checks/*.json`, summarized in `reports/page_checks.md`. Edits
that pass its guards are made by `--apply`; 44 edits were HELD back because they
need a human to look at the scan (35 "edits remove N words", 7 "added wording
not in OCR text", 1 "text to find does not occur exactly once"). Today the only
way to clear them is to open the PDF by hand and then run
`--apply <stem>:<index> --include-held` blind. We need a review setup that shows
each held edit beside the cited scan page and records verdicts.

## Decisions (from brainstorming)

- **Scope**: only the 44 HELD edits, not the already-applied ones.
- **Verdicts**: Accept / Reject / Skip. Skip leaves the edit held for a later pass.
- **Execution**: the tool suggests `check_pages.py --apply ... --include-held`
  commands; the user runs them.
- **Approach**: small stdlib local server with a side-by-side browser UI,
  over static pre-rendered HTML (more friction) and a terminal loop (worse for
  comparing dense two-column scans).

## Design

New script `src/review_page_checks.py`, two modes:

- `--serve` — run the browser review (with `--port`, default 8000, localhost only).
- `--finish` — process recorded decisions: strip rejected edits from the check
  JSONs, print the `--include-held` command for accepted targets.

It never touches `issues/*.json` itself. Check JSONs live in gitignored `work/`,
so removing rejected edits there is not corpus mutation.

### Architecture

Pure stdlib `http.server`; HTML/CSS/JS embedded as a single string constant in
the script. No new dependencies. Reuse:

- `check_pages.review_edits` for the held/ready decision, so the review queue is
  guaranteed to be exactly what `--apply` considers held (no guard-logic drift),
- `pipeline_common.parse_text_pages` for the OCR source,
- `extract_pdf_pages.render_page_png` (pypdfium2) for scan rendering.

### Components

1. **Queue builder** — walks `work/page_checks/*.json`. Per check, mirrors
   `check_pages.apply_check`'s loading (issue by `articles[].index`, source via
   `parse_text_pages`) and calls `review_edits(text, edits, source)`. Held edits
   form the queue; already-applied and newly-ready edits are skipped. Queue item:
   stem, article index, article id, headline, edit (find/replace/reason/page),
   hold reason, and the article's `unreadable_or_missing` note when present.
2. **Server** — routes:
   - `GET /` — the review page.
   - `GET /api/queue` — remaining items (decided ones excluded).
   - `GET /page?stem=&page=` — PNG, rendered on the fly into
     `work/review/cache/` (filesystem cache keyed by stem/page/dpi).
   - `POST /api/decision` — appends `{stem, index, find, verdict, at}` to
     `work/review/decisions.jsonl`.
3. **Review page** — split view. Left: scrollable/zoomable scan with ◀ ▶ page
   nudge buttons (citations can be off by one). Right: headline + article id,
   hold-reason badge, `find`/`replace` with word-level diff highlighting,
   `unreadable_or_missing` note when present. Buttons and keys: `A` accept,
   `R` reject, `S` skip, `←/→` navigate, `U` undo (truncates last JSONL line).
   Progress indicator "17 / 44 decided".
4. **`--finish`** — reads `decisions.jsonl` (last verdict per edit wins),
   removes rejected edits from their `work/page_checks/*.json` (dropping
   fully-emptied article entries), archives the JSONL to
   `decisions.<date>.jsonl` so re-runs are no-ops, and prints one
   `uv run python src/check_pages.py --apply <targets> --include-held` command
   covering the accepted targets, plus reject/skip counts.

### Data flow

```
work/page_checks/*.json + issues/*.json + text/*.txt
        │  queue builder (review_edits)
        ▼
   browser verdicts
        │  POST
        ▼
work/review/decisions.jsonl
        │  --finish
        ▼
printed check_pages --apply <targets> --include-held command   (user runs it)
+ pruned work/page_checks/*.json
```

Skipped edits stay held and reappear in the next review session.

### Error handling

- Missing `issues/`/`text/` file referenced by a check → item listed separately
  on the finish view ("couldn't load, inspect by hand"); never crashes the queue.
- Missing `pdfs/{stem}.pdf` → `/page` 404; UI shows "scan not found" but the
  edit stays verdict-able.
- Stale checks (issue text changed since check ran) → `review_edits` reports
  applied (dropped) or still-held; edits whose `find` no longer matches surface
  via the existing "does not occur exactly once" hold reason.
- Malformed JSONL lines in `--finish` → skipped with a warning; duplicate
  verdicts → last wins (this is also how Undo works).
- PNG cache is disposable (`work/review/cache/`); server binds localhost only.
- `--finish` archives the JSONL after processing, so it cannot double-execute.

### Testing

The repo has no test suite; this tool follows the existing verification culture:

1. Run `--serve` against the real queue and click ~5 items covering each hold
   reason, verifying each shown scan matches its cited page.
2. Run `--finish` against a hand-written sample `decisions.jsonl` to confirm the
   printed command names exactly the accepted targets and rejected edits vanish
   from their check JSONs.
3. After running the printed command, `git diff issues/` is the final eyeball
   gate before commit.

The word-level diff helper (word LCS) is the only non-trivial pure function;
document it with docstring examples.
