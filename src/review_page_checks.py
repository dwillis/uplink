#!/usr/bin/env python3
"""
Review held page-check edits in a browser, next to the cited scan pages.

check_pages.py holds back edits it doesn't dare make alone (big removals,
added wording the OCR doesn't support). --serve shows each held edit beside
the scan page it cites and records accept/reject/skip verdicts to
work/review/decisions.jsonl; --finish prunes rejected edits from the check
files and prints the check_pages.py command that makes the accepted ones.

Usage:
    uv run python src/review_page_checks.py --list           # the queue, as JSON
    uv run python src/review_page_checks.py --serve          # review in browser
    uv run python src/review_page_checks.py --finish         # prune rejects, print command
"""

import argparse
import json
import os
import re
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
from check_pages import (  # noqa: E402
    CHECKS_DIR, DPI, PDF_DIR, RENDER_LOCK, load_issue, page_count, review_edits, write_summary)
from fidelity import IssueSource  # noqa: E402
from pipeline_common import TEXT_DIR, WORK_DIR  # noqa: E402

REVIEW_DIR = WORK_DIR / "review"
CACHE_DIR = REVIEW_DIR / "cache"
DECISIONS_PATH = REVIEW_DIR / "decisions.jsonl"


def word_diff(old, new):
    r"""Align two strings word for word as (tag, text) runs.

    Tags: "eq" (in both), "del" (only in old), "ins" (only in new).
    Whitespace stays attached to its word so runs concatenate losslessly.

    >>> word_diff("a b c", "a x c")
    [('eq', 'a '), ('del', 'b '), ('ins', 'x '), ('eq', 'c')]
    >>> word_diff("", "new words")
    [('ins', 'new words')]
    >>> word_diff("gone.", "")
    [('del', 'gone.')]
    >>> "".join(t for _, t in word_diff("one two  three", "one three"))
    'one two  three'
    >>> "".join(t for _, t in word_diff("\n\nabc ", "abc "))
    '\n\nabc '
    """
    import difflib
    old_t, new_t = re.findall(r"\S+\s*|\s+", old), re.findall(r"\S+\s*|\s+", new)
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old_t, new_t).get_opcodes():
        if tag == "equal":
            out.append(("eq", "".join(old_t[i1:i2])))
        elif tag == "delete":
            out.append(("del", "".join(old_t[i1:i2])))
        elif tag == "insert":
            out.append(("ins", "".join(new_t[j1:j2])))
        else:  # replace = a del followed by an ins
            out.append(("del", "".join(old_t[i1:i2])))
            out.append(("ins", "".join(new_t[j1:j2])))
    return out


def build_queue():
    """Every edit review_edits() still holds, across all saved checks.

    Items carry everything the review page shows; unreviewable entries name a
    check file that couldn't be loaded, for the finish view.
    """
    queue, unreviewable = [], []
    for path in sorted(CHECKS_DIR.glob("*.json")):
        try:
            check = json.loads(path.read_text())
            issue = load_issue(check["stem"])
            if not (TEXT_DIR / f"{check['stem']}.txt").exists():
                raise FileNotFoundError(f"text/{check['stem']}.txt")
            source = IssueSource(check["stem"])
            pdf = PDF_DIR / f"{check['stem']}.pdf"
            pages_total = page_count(check["stem"]) if pdf.exists() else 0
        except Exception as e:
            unreviewable.append({"stem": path.stem, "why": f"couldn't load: {e}"})
            continue
        by_id = {a["id"]: i for i, a in enumerate(issue["articles"])}
        for r in check["articles"]:
            i = by_id.get(r["id"])
            if i is None:
                unreviewable.append(
                    {"stem": check["stem"], "article": r["index"],
                     "why": f"article id {r.get('id')!r} not in the issue"})
                continue
            _, held = review_edits(issue["articles"][i]["full_text"], r["edits"], source)
            for e, why in held:
                queue.append({
                    "stem": check["stem"], "index": r["index"], "id": r["id"],
                    "headline": r["headline"], "page": e["page"],
                    "find": e["find"], "replace": e["replace"],
                    "reason": e["reason"], "held": why,
                    "diff": word_diff(e["find"], e["replace"]),
                    "note": r.get("unreadable_or_missing", ""),
                    "page_count": pages_total,
                })
    return queue, unreviewable


def main():
    ap = argparse.ArgumentParser(description="Review held page-check edits against their scans")
    ap.add_argument("--list", action="store_true", help="Print the held-edit queue as JSON")
    ap.add_argument("--serve", action="store_true", help="Run the browser review on localhost")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--finish", action="store_true",
                    help="Prune rejected edits and print the apply command")
    args = ap.parse_args()
    if args.list:
        queue, unreviewable = build_queue()
        print(json.dumps({"total": len(queue), "unreviewable": unreviewable, "items": queue},
                         indent=2, ensure_ascii=False))
        return
    ap.error("pass --list, --serve or --finish")


if __name__ == "__main__":
    main()
