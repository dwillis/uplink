#!/usr/bin/env python3
"""
Recover source text that no stored article claims.

An article cut at a page jump can still end in a full stop, and an article
the inventory missed leaves no trace in the JSON at all. Both leave a long
run of unclaimed text in the OCR source. This script finds those runs, asks
the model which article each belongs to (or whether it is a missing article,
or just an ad, form or masthead), then re-extracts the affected articles.

A re-extracted article is accepted only if it keeps the wording already
stored, picks up the passages assigned to it, and doesn't absorb a neighbour.

Usage:
    uv run python src/recover_orphans.py --list          # unclaimed runs, no LLM calls
    uv run python src/recover_orphans.py                 # every issue
    uv run python src/recover_orphans.py 2006_05 1995_06
"""

import argparse
import json
from datetime import date

from extract_articles import DEFAULT_MODEL, extract_batched, repair_prompt, scan_corrected, strip_heading
from fidelity import MIN_SUPPORT, MIN_WORDS, IssueSource, merge_others, phrases, problems, tokens
from pipeline_common import ISSUES_DIR

MIN_RUN = 60       # unclaimed words that make a run worth asking about
BRIDGE = 12        # claimed words tolerated inside a run (OCR drift, stray matches)
MAX_SHARED = 0.15

ASSIGN_SYSTEM_PROMPT = """\
You are checking a journalism newsletter that was split into articles. You \
get the stored articles of one issue (index, headline, author, opening and \
closing words) and passages of the issue's text that no stored article \
contains, in lowercase without punctuation. Say where each passage belongs:

- "article": it is part of a stored article, usually the continuation after \
a page jump. Give its article_index.
- "missing": it is, or is part of, a separate editorial article or column \
that is not in the stored list. Give its headline and byline as printed. Use \
the same headline for passages of the same missing article.
- "other": advertisement, conference or book promotion, order or \
registration form, masthead, staff or services box, contributor notes, table \
of contents, "Inside Uplink" preview of the issue, spreadsheet screenshot or data figure, or garbled text.

Passages may start or end with a few words of something else; judge by the \
bulk. Prefer "other" when unsure. Return one assignment per passage."""

ASSIGN_SCHEMA = {
    "type": "object",
    "properties": {
        "assignments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "passage": {"type": "integer"},
                    "kind": {"type": "string", "enum": ["article", "missing", "other"]},
                    "article_index": {"type": "integer"},
                    "headline": {"type": "string"},
                    "byline": {"type": "string"},
                },
                "required": ["passage", "kind"],
            },
        }
    },
    "required": ["assignments"],
}


def unclaimed_runs(source, claimed):
    """[(start, end, unclaimed word count)] for long unclaimed stretches."""
    runs, start, last = [], None, None
    for k in range(len(source.tokens)):
        if k in claimed:
            continue
        if start is not None and k - last > BRIDGE:
            runs.append((start, last + 1))
            start = None
        if start is None:
            start = k
        last = k
    if start is not None:
        runs.append((start, last + 1))
    counted = [(a, b, sum(1 for k in range(a, b) if k not in claimed)) for a, b in runs]
    return [r for r in counted if r[2] >= MIN_RUN]


def words(source, a, b):
    return " ".join(source.tokens[max(0, a):b])


def assign_prompt(source, articles, runs):
    listing = "\n".join(
        f"[{i}] {a['headline']} | {a.get('author_name', '')} | opens: {' '.join(a['full_text'].split()[:14])}"
        f" | closes: {' '.join(a['full_text'].split()[-30:])}" for i, a in enumerate(articles))
    passages = []
    for n, (a, b, size) in enumerate(runs):
        text = words(source, a, b) if b - a <= 260 else f"{words(source, a, a + 180)} [...] {words(source, b - 80, b)}"
        passages.append(f"PASSAGE {n} ({size} words; preceded by: \"{words(source, a - 15, a)}\")\n{text}")
    return f"STORED ARTICLES\n{listing}\n\nUNCLAIMED PASSAGES\n\n" + "\n\n".join(passages)


def recovery_prompt(source, article, item, runs):
    prompt = repair_prompt(source, article, item)
    passages = "\n".join(f"- {words(source, a, min(b, a + 60))} ... {words(source, max(a, b - 25), b)}"
                         for a, b, _ in runs)
    return (f"{prompt}\n\n--- END OF ISSUE TEXT ---\nAn earlier check found that these passages belong to this "
            f"article and were left out. Include them in their proper place, with the rest of the article:\n{passages}")


def position(source, text):
    """Where a text sits in the source, to keep articles in reading order."""
    hits = [source.positions[p][0] for p in phrases(tokens(text)[:80]) if len(source.positions.get(p, ())) == 1]
    return min(hits) if hits else len(source.tokens)


def load(stem):
    return json.loads((ISSUES_DIR / f"{stem}.json").read_text())


def main():
    parser = argparse.ArgumentParser(description="Recover source text that no stored article claims")
    parser.add_argument("stems", nargs="*", help="Issue stems (default: all)")
    parser.add_argument("--list", action="store_true", help="Print unclaimed runs and exit")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Anthropic model (default: {DEFAULT_MODEL})")
    args = parser.parse_args()

    stems = args.stems or sorted(p.stem for p in ISSUES_DIR.glob("*.json") if p.stem != "cleaned_stories")
    issues = {}
    for stem in stems:
        articles = load(stem)["articles"]
        source = IssueSource(stem)
        covers = [source.covered([a.get("full_text", "")]) for a in articles]
        runs = unclaimed_runs(source, set().union(*covers))
        if runs:
            issues[stem] = (articles, source, covers, runs)
    if args.list:
        for stem, (_, source, _, runs) in issues.items():
            for a, b, size in runs:
                print(f"{stem} {size:5d}  {words(source, a, a + 25)}")
        return

    order = list(issues)
    print(f"Assigning {sum(len(v[3]) for v in issues.values())} passage(s) in {len(order)} issue(s)", flush=True)
    answers = extract_batched([assign_prompt(issues[s][1], issues[s][0], issues[s][3]) for s in order],
                              args.model, ASSIGN_SYSTEM_PROMPT, ASSIGN_SCHEMA)

    protected = scan_corrected()
    jobs = []  # (stem, article index or None, article stub, runs)
    for stem, answer in zip(order, answers):
        if isinstance(answer, Exception):
            print(f"  [ERROR] {stem}: {answer}")
            continue
        articles, _, _, runs = issues[stem]
        existing, missing = {}, {}
        for item in answer.get("assignments", []):
            n = item.get("passage", -1)
            if not 0 <= n < len(runs):
                continue
            if item["kind"] == "article" and 0 <= item.get("article_index", -1) < len(articles):
                existing.setdefault(item["article_index"], []).append(runs[n])
            elif item["kind"] == "missing" and item.get("headline"):
                missing.setdefault((item["headline"], item.get("byline", "")), []).append(runs[n])
        # Leave scan-corrected articles alone, and don't add them a second time.
        safe = {i for i, a in enumerate(articles) if a.get("id") in protected}
        titles = {articles[i]["headline"].lower() for i in safe}
        jobs += [(stem, i, articles[i], r) for i, r in existing.items() if i not in safe]
        jobs += [(stem, None, {"headline": h, "author_name": by}, r) for (h, by), r in missing.items()
                 if h.lower() not in titles]
    print(f"Re-extracting {len(jobs)} article(s), {sum(j[1] is None for j in jobs)} of them missing", flush=True)
    if not jobs:
        return
    results = extract_batched([recovery_prompt(issues[s][1], art, {}, r) for s, _, art, r in jobs], args.model)

    changes = {}
    for (stem, i, article, runs), result in zip(jobs, results):
        label = f"{stem}[{'new' if i is None else i}] {article['headline'][:50]}"
        if isinstance(result, Exception):
            print(f"  [ERROR] {label}: {result}")
            continue
        _, source, covers, _ = issues[stem]
        text = result.get("full_text", "")
        others = merge_others(covers, i)
        score, mine = source.score(text, others), source.covered([text])
        wanted = {k for a, b, _ in runs for k in range(a, b)} - others
        old = covers[i] if i is not None else set()
        got = len(wanted & mine) / max(1, len(wanted))
        kept = len(old & mine) / max(1, len(old)) if old else 1.0
        base = source.score(article.get("full_text", ""), others)["shared"] if i is not None else 0.0
        ok = (score["words"] >= MIN_WORDS and (score["support"] or 0) >= MIN_SUPPORT
              and score["shared"] <= max(MAX_SHARED, base) and got >= 0.4 and kept >= 0.85)
        before = len(tokens(article.get("full_text", "")))
        print(f"  [{'OK' if ok else 'REFUSED'}] {label}: {before} -> {score['words']} words "
              f"(recovered {got:.0%}, kept {kept:.0%}, support {score['support'] or 0:.0%}, shared {score['shared']:.0%})")
        if ok:
            changes.setdefault(stem, []).append((i, article, result, score))
            if i is None:
                covers.append(mine)  # so a second "missing" job can't add the same text again
            else:
                covers[i] = mine

    for stem, items in changes.items():
        data = load(stem)
        source = issues[stem][1]
        added = []
        for i, article, result, score in items:
            if i is None:
                target = {"headline": article["headline"], "kicker": "", "author_name": "", "author_title": "",
                          "affiliation": "", "full_text": ""}
            else:
                target = data["articles"][i]
            target["full_text"] = strip_heading(result["full_text"], target["headline"])
            for key in ("author_name", "affiliation", "author_title"):
                target[key] = target.get(key) or result.get(key, "")
            # Derived from the old text; the backfill scripts regenerate these.
            target.update(summary="", keywords=[], topics=[], technologies=[])
            target["provenance"] = {"extracted_by": args.model, "extracted_at": date.today().isoformat(),
                                    "verified": not problems(score)}
            if i is None:
                added.append(target)
        # Insert last, so the indices above stay valid.
        for target in added:
            where = position(source, target["full_text"])
            at = next((k for k, a in enumerate(data["articles"]) if position(source, a["full_text"]) > where),
                      len(data["articles"]))
            data["articles"].insert(at, target)
        path = ISSUES_DIR / f"{stem}.json"
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n")
        tmp.replace(path)
    done = [x for v in changes.values() for x in v]
    print(f"Extended {sum(x[0] is not None for x in done)} article(s), added {sum(x[0] is None for x in done)}")


if __name__ == "__main__":
    main()
