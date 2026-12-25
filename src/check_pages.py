#!/usr/bin/env python3
"""
Check stored articles against their page scans with a vision model, via llm.

src/fidelity.py compares articles with the OCR text, so it can't tell a lost
paragraph from bad OCR or a neighbouring ad. This shows a model every page of
the issue next to the stored text and asks for exact find/replace corrections.

Checking never edits issues/. Proposals go to work/page_checks/<stem>.json and
a readable summary to reports/page_checks.md; --apply makes the edits that
pass the guards in review_edits() and lists the ones held back.

Usage:
    uv run python src/check_pages.py --flagged --dry-run      # list, estimate cost
    uv run python src/check_pages.py --flagged                # articles failing fidelity.py
    uv run python src/check_pages.py 1995_12:2 2006_01:0      # particular articles
    uv run python src/check_pages.py --apply                  # make the accepted edits
    uv run python src/check_pages.py 1995_12:4 --apply --include-held  # after looking at the scan

Issues already checked are skipped unless --force. An issue is one request.
"""

import argparse
import json
import os
import re
import sys
import tempfile
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import llm
import pypdf

sys.path.insert(0, os.path.dirname(__file__))
from extract_pdf_pages import render_page_png  # noqa: E402
from fidelity import MIN_SUPPORT, IssueSource, phrases, problems, tokens  # noqa: E402
from pipeline_common import ISSUES_DIR, PDF_DIR, REPORTS_DIR, WORK_DIR  # noqa: E402

DEFAULT_MODEL = "anthropic/claude-opus-5-6"
CHECKS_DIR = WORK_DIR / "page_checks"
SUMMARY = REPORTS_DIR / "page_checks.md"
DPI = 150
RENDER_LOCK = threading.Lock()  # PDFium is not thread-safe
MAX_REMOVED = 40        # words an article may lose before a person should look
MIN_CHECKED = 12        # added words needed before comparing them with the OCR

# Rough cost estimate: $ per million input/output tokens, tokens per page image
# at DPI, and output tokens (thinking included) per article.
PRICES = {"anthropic/claude-opus-5-6": (4, 20), "anthropic/claude-sonnet-5-6": (2, 10)}
PAGE_TOKENS, ARTICLE_OUTPUT = 3000, 1500

SYSTEM = """You proofread a digital archive of Uplink, a journalism newsletter, against scans of the printed pages. You get every scanned page of one issue, in order, then the stored text of some of its articles. For each article, find where the stored text differs from print, and give corrections as exact edits.

Report:
- text that was printed but is missing, including whole continuations on later pages ("continued on page N" / "from page one"). Give the missing text in full, never abridged.
- wrong, invented or garbled words, names, numbers, addresses and code
- sentences joined falsely, repeated, out of order, or belonging to another article
- missing punctuation that changes the meaning, such as dropped dashes or quotation marks around speech

Do not report:
- printed typos that the stored text corrects, line-break hyphens, curly versus straight quotes, dash style, paragraph breaks, capitals or italics
- missing headline, byline, pull quotes, captions, page numbers, staff boxes, ads or sidebars

Rules:
- Transcribe only what you can read on a page. Never guess: if words are cut off, faded or on a page that was not scanned, say so in "unreadable_or_missing" and leave the stored text alone.
- "find" is copied character for character from the stored text and occurs in it exactly once. Keep it short, but long enough to be unique.
- "replace" is what takes its place. To insert text, repeat the "find" words with the new text before or after them.
- Edits must not overlap.
- In new text use straight quotes, " - " for dashes, a blank line between paragraphs, and rejoin words hyphenated at line ends.
- Verdict "faithful" means no edits. "corrected" means your edits make it match print. "incomplete" means part of the article is not in the scans, whether or not you also have edits."""

SCHEMA = {
    "type": "object",
    "properties": {"articles": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "index": {"type": "integer"},
            "pages": {"type": "array", "items": {"type": "integer"},
                      "description": "Scan numbers where the article is printed"},
            "edits": {"type": "array", "items": {
                "type": "object",
                "properties": {
                    "page": {"type": "integer", "description": "Scan number that shows the printed wording"},
                    "find": {"type": "string"},
                    "replace": {"type": "string"},
                    "reason": {"type": "string", "description": "A few words"},
                },
                "required": ["page", "find", "replace", "reason"],
                "additionalProperties": False,
            }},
            "unreadable_or_missing": {"type": "string", "description": "Empty if nothing"},
            "verdict": {"type": "string", "enum": ["faithful", "corrected", "incomplete"]},
        },
        "required": ["index", "pages", "edits", "unreadable_or_missing", "verdict"],
        "additionalProperties": False,
    }}},
    "required": ["articles"],
    "additionalProperties": False,
}


def load_issue(stem):
    return json.loads((ISSUES_DIR / f"{stem}.json").read_text())


def flagged():
    """{stem: [article indexes]} for every article fidelity.py objects to."""
    out = {}
    for path in sorted(ISSUES_DIR.glob("*.json")):
        articles = load_issue(path.stem)["articles"]
        hits = [i for i, s in enumerate(IssueSource(path.stem).score_all(articles)) if problems(s)]
        if hits:
            out[path.stem] = hits
    return out


def page_count(stem):
    return len(pypdf.PdfReader(PDF_DIR / f"{stem}.pdf").pages)


def build_prompt(articles, indexes, pages):
    listing = "\n".join(f"[{i}] {a['headline']}" for i, a in enumerate(articles))
    bodies = "\n\n".join(
        f'<article index="{i}" headline={json.dumps(articles[i]["headline"])}>\n'
        f'{articles[i]["full_text"]}\n</article>' for i in indexes)
    return (f"The {pages} images are scans 1 to {pages} of the issue. Printed page numbers may differ.\n\n"
            f"Every item stored for this issue, so you can tell where one ends and another begins:\n{listing}\n\n"
            f"Check these {len(indexes)} article(s), and return one entry for each:\n\n{bodies}")


def check_issue(stem, indexes, model, effort):
    articles = load_issue(stem)["articles"]
    pages = page_count(stem)
    options = {"thinking_effort": effort} if "thinking_effort" in model.Options.model_fields else {}
    with tempfile.TemporaryDirectory() as tmp:
        paths = [os.path.join(tmp, f"{n:02}.png") for n in range(1, pages + 1)]
        with RENDER_LOCK:
            for n, path in enumerate(paths):
                render_page_png(PDF_DIR / f"{stem}.pdf", n, path, dpi=DPI)
        for attempt in range(1, 7):
            try:
                response = model.prompt(
                    build_prompt(articles, indexes, pages), system=SYSTEM, schema=SCHEMA,
                    attachments=[llm.Attachment(path=p) for p in paths], **options)
                results = json.loads(response.text())["articles"]
                if sorted(r["index"] for r in results) != sorted(indexes):
                    raise ValueError(f"asked about {indexes}, got {[r['index'] for r in results]}")
                break
            except Exception as e:
                if getattr(e, "status_code", None) == 429 and attempt < 6:
                    time.sleep(15 * attempt)  # the key's connection limit
                elif not isinstance(e, (llm.ModelError, ValueError)) or attempt > 1:
                    raise  # a bad answer (JSON errors are ValueErrors) gets one retry
    usage = response.usage()
    for r in results:
        r["headline"] = articles[r["index"]]["headline"]
        r["id"] = articles[r["index"]]["id"]
    return {"stem": stem, "model": model.model_id, "checked_at": time.strftime("%Y-%m-%d"),
            "input_tokens": usage.input, "output_tokens": usage.output, "articles": results}


def is_applied(text, edit):
    """An insertion leaves its anchor behind, so look for the result too."""
    find, replace = edit["find"], edit["replace"]
    return find not in text if not replace else replace in text and (find in replace or find not in text)


def review_edits(text, edits, source, include_held=False):
    """Split outstanding edits into (accepted, [(edit, why held)]) without
    changing anything. Removals stand or fall together: making only some of
    them would leave fragments. `include_held` skips the guards that only ask
    for a person's judgement, not those for edits that can't be placed."""
    accepted, held, spans = [], [], []
    edits = [e for e in edits if not is_applied(text, e)]
    removed = sum(max(0, len(tokens(e["find"])) - len(tokens(e["replace"]))) for e in edits)
    for e in edits:
        why = None
        start = text.find(e["find"]) if e["find"] else -1
        span = (start, start + len(e["find"]))
        old, new = tokens(e["find"]), tokens(e["replace"])
        added = [p for p in phrases(new) if p not in set(phrases(old))]
        if start < 0 or text.count(e["find"]) != 1:
            why = "the text to find does not occur exactly once"
        elif any(span[0] < b and a < span[1] for a, b in spans):
            why = "overlaps another edit"
        elif include_held:
            pass
        elif len(old) > len(new) and removed > MAX_REMOVED:
            why = f"this article's edits remove {removed} words in all"
        elif len(added) >= MIN_CHECKED:
            support = sum(p in source.positions for p in added) / len(added)
            if support < MIN_SUPPORT:
                why = f"only {support:.0%} of the added wording is in the OCR text"
        if why:
            held.append((e, why))
        else:
            accepted.append(e)
            spans.append(span)
    return accepted, held


def apply_edits(text, edits):
    for e in sorted(edits, key=lambda e: text.find(e["find"]), reverse=True):
        at = text.find(e["find"])
        text = text[:at] + e["replace"] + text[at + len(e["find"]):]
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def apply_check(check, wanted, include_held=False):
    """Write one issue's accepted edits; returns (articles changed, edits made)."""
    stem, issue = check["stem"], load_issue(check["stem"])
    source, changed, made = IssueSource(stem), [], 0
    by_id = {a["id"]: i for i, a in enumerate(issue["articles"])}
    for r in check["articles"]:
        i = by_id.get(r["id"])
        if i is None or r["index"] not in wanted:
            continue
        article = issue["articles"][i]
        accepted, _ = review_edits(article["full_text"], r["edits"], source, include_held)
        if accepted:
            article["full_text"] = apply_edits(article["full_text"], accepted)
            changed.append(i)
            made += len(accepted)
    if changed:
        scores = source.score_all(issue["articles"])
        for i in changed:
            issue["articles"][i]["provenance"]["verified"] = not problems(scores[i])
        (ISSUES_DIR / f"{stem}.json").write_text(json.dumps(issue, indent=2) + "\n")
    return len(changed), made


def write_summary():
    """Rebuild reports/page_checks.md from every saved check."""
    checks = [json.loads(p.read_text()) for p in sorted(CHECKS_DIR.glob("*.json"))]
    counts, body = defaultdict(int), []
    for check in checks:
        source, by_id = IssueSource(check["stem"]), {a["id"]: a for a in load_issue(check["stem"])["articles"]}
        for r in check["articles"]:
            counts[r["verdict"]] += 1
            if r["verdict"] == "faithful" and not r["edits"]:
                continue
            body += [f"\n### {check['stem']} [{r['index']}] {r['headline']}",
                     f"\n{r['verdict']}; scans {', '.join(map(str, r['pages'])) or 'not found'}"]
            if r["unreadable_or_missing"]:
                body.append(f"\nNot recoverable: {r['unreadable_or_missing']}")
            text = by_id[r["id"]]["full_text"] if r["id"] in by_id else ""
            held = {id(e): why for e, why in review_edits(text, r["edits"], source)[1]}
            for e in r["edits"]:
                state = "applied" if is_applied(text, e) else f"HELD: {held[id(e)]}" if id(e) in held else "ready"
                body.append(f"\n- **{state}** (scan {e['page']}) {e['reason']}\n"
                            f"  - stored: {json.dumps(e['find'], ensure_ascii=False)}\n"
                            f"  - print: {json.dumps(e['replace'], ensure_ascii=False)}")
    head = ["# Articles checked against page scans", "",
            f"{sum(counts.values())} checked: " + ", ".join(f"{n} {v}" for v, n in sorted(counts.items())) + ".",
            "", "Written by `src/check_pages.py`. `ready` edits are made by `--apply`; "
            "`HELD` edits need a person to look at the scan."]
    SUMMARY.write_text("\n".join(head + body) + "\n")


def main():
    ap = argparse.ArgumentParser(description="Check stored articles against page scans")
    ap.add_argument("targets", nargs="*", help="stem:index, or a stem for its whole issue")
    ap.add_argument("--flagged", action="store_true", help="Articles that fail the source comparison")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--workers", type=int, default=2,
                    help="Parallel requests; raise it only if your API key allows more")
    ap.add_argument("--limit", type=int, help="Check at most this many issues")
    ap.add_argument("--force", action="store_true", help="Check issues again")
    ap.add_argument("--dry-run", action="store_true", help="List the work and its estimated cost")
    ap.add_argument("--apply", action="store_true", help="Make the accepted edits from saved checks")
    ap.add_argument("--include-held", action="store_true",
                    help="With --apply and named articles, also make their held edits")
    args = ap.parse_args()
    if args.include_held and not (args.apply and args.targets):
        ap.error("--include-held needs --apply and the articles you have looked at")

    jobs = defaultdict(set)
    if args.flagged:
        for stem, indexes in flagged().items():
            jobs[stem].update(indexes)
    for target in args.targets:
        stem, _, index = target.partition(":")
        total = len(load_issue(stem)["articles"])
        if index and not 0 <= int(index) < total:
            ap.error(f"{stem} has articles 0 to {total - 1}")
        jobs[stem].update([int(index)] if index else range(total))
    if not jobs and not args.apply:
        ap.error("name some articles or pass --flagged")

    saved = {p.stem: json.loads(p.read_text()) for p in CHECKS_DIR.glob("*.json")}
    if args.apply:
        # Repaired articles drop out of flagged(), so go by what was checked.
        articles = edits = 0
        for stem, check in saved.items():
            wanted = {r["index"] for r in check["articles"]}
            if args.targets and not args.flagged:
                wanted &= jobs.get(stem, set())
            a, e = apply_check(check, wanted, args.include_held)
            articles, edits = articles + a, edits + e
        write_summary()
        print(f"{edits} edit(s) made in {articles} article(s). See {SUMMARY.relative_to(REPORTS_DIR.parent)}")
        return

    work = []
    for stem, indexes in sorted(jobs.items()):
        done = {r["index"] for r in saved.get(stem, {}).get("articles", [])}
        left = sorted(indexes if args.force else indexes - done)
        if left:
            work.append((stem, left))
    work = work[:args.limit]
    pages, count = sum(page_count(s) for s, _ in work), sum(len(i) for _, i in work)
    print(f"{count} article(s) in {len(work)} issue(s), {pages} pages")
    if args.model in PRICES:
        cost_in, cost_out = PRICES[args.model]
        print(f"Rough cost: ${(pages * PAGE_TOKENS * cost_in + count * ARTICLE_OUTPUT * cost_out) / 1e6:.2f}")
    if args.dry_run:
        for stem, indexes in work:
            print(f"  {stem} {indexes}")
        return

    model = llm.get_model(args.model)
    CHECKS_DIR.mkdir(parents=True, exist_ok=True)
    failed = 0

    def run(job):
        try:
            return check_issue(*job, model, args.effort)
        except Exception as e:  # one bad issue must not lose the others
            return e

    with ThreadPoolExecutor(args.workers) as pool:
        for (stem, _), check in zip(work, pool.map(run, work)):
            if isinstance(check, Exception):
                failed += 1
                print(f"  [ERROR] {stem}: {type(check).__name__}: {str(check)[:200]}", flush=True)
                continue
            new = {r["index"] for r in check["articles"]}
            kept = [r for r in saved.get(stem, {}).get("articles", []) if r["index"] not in new]
            check["articles"] = sorted(kept + check["articles"], key=lambda r: r["index"])
            (CHECKS_DIR / f"{stem}.json").write_text(json.dumps(check, indent=2) + "\n")
            print(f"  {stem}: " + "; ".join(f"[{r['index']}] {r['verdict']}, {len(r['edits'])} edit(s)"
                                            for r in check["articles"] if r["index"] in new)
                  + f" ({check['input_tokens']} in, {check['output_tokens']} out)", flush=True)
    write_summary()
    print(f"Proposals: {SUMMARY.relative_to(REPORTS_DIR.parent)}")
    if failed:
        sys.exit(f"{failed} issue(s) failed; run the same command again to retry them")


if __name__ == "__main__":
    main()
