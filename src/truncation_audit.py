#!/usr/bin/env python3
"""
Measure the report's possibly-truncated articles against the OCR source.

report.py's truncation flags ("very short", "no sentence-ending
punctuation", ...) look at the stored full_text alone, so they can't tell
a genuinely short calendar item from an extraction cut. For each flagged
article this script locates the tail of its full_text inside the issue's
text/*.txt OCR source, then measures how much source text follows the cut
before the next article's opening words, a page marker, or the end of the
file -- an upper bound on the text the extraction lost. A cut followed by
nothing meaningful (or by ad/furniture text) comes back "complete": a
false alarm worth knowing about.

Writes reports/truncation_audit.md (a re-extraction worklist sorted by
measured missing text) and prints a summary. Pure stdlib, no LLM calls.

Usage:
    uv run python src/truncation_audit.py                   # audit flagged articles
    uv run python src/truncation_audit.py --all             # audit every article
    uv run python src/truncation_audit.py --issue 2006_11   # JSON detail for one issue
"""

import argparse
import bisect
import difflib
import json
import re
from collections import defaultdict

from pipeline_common import ISSUES_DIR, PAGE_HEADER_RE, REPORTS_DIR, TEXT_DIR
from report import load_json, looks_truncated, normalize_for_compare

PROBE_CHARS = 60        # tail/head probe length, in normalized chars
MATCH_COVERAGE = 0.75   # fraction of a probe that must be found in the source window
MAX_OCCURRENCES = 30    # per anchor word when fuzzy-searching a probe

# Page furniture that can sit between an article's end and whatever
# follows it in the OCR stream. "Continued FROM page" headers belong to
# other articles' resumed text; "Continued ON page" pointers are this
# article's own jump, so they are not furniture (classify_window treats
# them as truncation evidence).
FURNITURE_LINE_RE = re.compile(
    r"^(?:"
    r"page \d+"
    r"|[-=#*_.\s]*\d{0,3}[-=#*_.\s]*"                      # separators, bare page/column numbers
    r"|uplink\b.*\b(?:19|20)\d\d.*"                        # running headers / masthead lines
    r"|a newsletter for\b.*"                              # NICAR masthead tagline
    r"|missouri institute\b.*"                             # NICAR masthead logo line
    r"|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*"
    r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)?[a-z]*\s*"  # masthead date lines
    r"(?:19|20)\d\d\s*$"
    r"|volume \d+.*"
    r"|\d{0,3}\s*(?:cont(?:inues?|inued)?\s+from|from)\s+page.*"  # another article's jump header
    r")\s*$",
    re.IGNORECASE,
)
JUMP_FROM_RE = re.compile(r"(?:cont(?:inues?|inued)?\s+)?from\s+page", re.IGNORECASE)
JUMP_POINTER_RE = re.compile(r"cont(?:inues?|inued|'d)?\s+on\s+page", re.IGNORECASE)
MID_SENTENCE_RE = re.compile(r"^[“\"'‘(\[]*\s*[a-z]")
AD_HINT_RE = re.compile(r"(https?://|www\.|\$\d|\(\d{3}\)|\b\d{3}-\d{3}-\d{4}\b|\(\d{3}\)\s*\d{3}-\d{4})")
# A closing paren/colon/bracket is not a sentence ending -- "Winners" ends
# "(See Story No. 20921)" and its awards list continues in the source.
TERMINAL_CHARS = ".!?\"'”"
CAPS_RATIO_MIN = 0.35
# Many Uplink items legitimately close with a contact line; an email/URL/
# phone in the last stretch reads as a clean ending even without punctuation.
CONTACT_END_LOOSE_RE = re.compile(
    r"(\S+@\S+|https?://\S+|www\.\S+|\d{3}-\d{3}-\d{4}|\(\d{3}\)\s*\d{3}-\d{4})\s*$"
)


def ends_mid_sentence(full_text):
    """True if the stored full_text itself stops mid-flow: no terminal
    punctuation and no contact-style ending."""
    stripped = full_text.rstrip()
    if not stripped:
        return False
    if stripped[-1] in TERMINAL_CHARS:
        return False
    return not CONTACT_END_LOOSE_RE.search(stripped[-80:])


def normalize_with_offsets(raw):
    """Lowercase and collapse whitespace runs to single spaces.

    Returns (norm, norm_to_raw), where norm_to_raw[i] is the raw-file
    offset of norm[i], so positions found in normalized space can be
    mapped back for raw snippets and missing-char counts.
    """
    out = []
    offsets = []
    i, n = 0, len(raw)
    while i < n:
        if raw[i].isspace():
            j = i + 1
            while j < n and raw[j].isspace():
                j += 1
            out.append(" ")
            offsets.append(i)
            i = j
        else:
            out.append(raw[i].lower())
            offsets.append(i)
            i += 1
    return "".join(out), offsets


def locate_query(norm_source, probe):
    """Locate `probe` (normalized) inside norm_source, exactly or fuzzily.

    Returns {"start", "end", "coverage"}, or None. Fuzzy search anchors on
    the probe's distinctive words and scores windows with difflib (the two
    OCR passes drift, so exact matches aren't guaranteed). The probe must
    match through near its end -- the interesting position is where its
    final words sit in the source.
    """
    pos = norm_source.find(probe)
    if pos >= 0:
        return {"start": pos, "end": pos + len(probe), "coverage": 1.0}
    anchors = [w for w in reversed(probe.split()) if len(w) >= 5][:6]
    best = None
    for word in anchors:
        start = 0
        occurrences = 0
        while occurrences < MAX_OCCURRENCES:
            p = norm_source.find(word, start)
            if p < 0:
                break
            start = p + len(word)
            occurrences += 1
            lo = max(0, p - len(probe) - 20)
            hi = min(len(norm_source), p + len(probe) + 20)
            window = norm_source[lo:hi]
            matcher = difflib.SequenceMatcher(None, probe, window, autojunk=False)
            blocks = [b for b in matcher.get_matching_blocks() if b.size >= 3]
            if not blocks:
                continue
            last = blocks[-1]
            if last.a + last.size < len(probe) - 15:
                continue
            coverage = sum(b.size for b in blocks) / len(probe)
            if coverage < MATCH_COVERAGE:
                continue
            if best is None or coverage > best["coverage"]:
                first = blocks[0]
                best = {"start": lo + first.b, "end": lo + last.b + last.size,
                        "coverage": coverage}
        if best and best["coverage"] >= 0.9:
            break
    return best


def classify_window(raw_window, other_headlines, full_text):
    """Classify what follows the cut in the raw source.

    Looks past leading page furniture (markers, running headers, other
    articles' jump headers) at the first real content, then applies, in
    order: the next article's headline (clean boundary -> complete), this
    article's own "continued on page" pointer (truncated by construction),
    another article's resumed text (ownership undecidable -> ambiguous),
    lowercase-opening text (mid-sentence continuation -> truncated),
    caps-heavy ad text (complete), and -- for full_text that itself ends
    mid-sentence -- prose following the cut (most likely this article's
    own continuation -> truncated). Returns (verdict, lead_text,
    measured) -- `measured` False when the lost text is known to live
    outside this window (jump pointers, page-boundary cuts), so the
    missing-chars figure should be suppressed.
    """
    mid_sentence = ends_mid_sentence(full_text)
    text = raw_window[:500]
    lead_lines = []
    saw_jump_from = False
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        bare = s.lstrip("*#")
        if not bare or FURNITURE_LINE_RE.match(bare):
            if bare and JUMP_FROM_RE.search(bare):
                saw_jump_from = True
            continue
        lead_lines.append(s)
        if len(lead_lines) >= 2:
            break
    if not lead_lines:
        if mid_sentence:
            # The text stops mid-sentence at a page/EOF boundary: the
            # continuation lives on a later page, outside this window.
            return ("truncated",
                    "ends mid-sentence at a page/file boundary; continuation not in this window",
                    False)
        return "complete", "(only page furniture follows)", True
    lead = " ".join(lead_lines)
    bare_lead = lead.lstrip("*#")

    norm_lead = normalize_for_compare(bare_lead)
    for h in other_headlines:
        norm_h = normalize_for_compare(h)
        if norm_h and (norm_h.startswith(norm_lead[:30]) or norm_lead.startswith(norm_h[:30])):
            return "complete", lead, True  # the next article starts here
    if JUMP_POINTER_RE.search(bare_lead):
        # The extraction stopped at the article's own jump pointer; the
        # jumped text lives elsewhere in the issue.
        return ("truncated",
                "cut ends at a 'continued on page …' jump pointer; jumped text elsewhere",
                False)
    if saw_jump_from:
        return "ambiguous", lead, True
    if MID_SENTENCE_RE.match(bare_lead):
        return "truncated", lead, True
    letters = [c for c in lead if c.isalpha()]
    caps_ratio = (sum(1 for c in letters if c.isupper()) / len(letters)) if letters else 0.0
    if len(AD_HINT_RE.findall(text)) >= 2 and caps_ratio >= CAPS_RATIO_MIN:
        return "complete", lead, True
    if mid_sentence:
        # The stored full_text itself ends mid-sentence, and the next
        # article's headline is not what follows -- so this prose is most
        # likely the tail of this article that the extraction lost.
        return "truncated", lead, True
    return "ambiguous", lead, True


def new_row(stem, index, article, reason):
    return {
        "stem": stem,
        "index": index,
        "id": article.get("id", ""),
        "headline": article.get("headline", ""),
        "reason": reason,
        "text_chars": len(article.get("full_text", "")),
        "verdict": "?",
        "missing": None,
        "snippet": "",
        "confidence": "ok",
    }


def audit_one(stem, index, article, reason, norm_text, ctx):
    row = new_row(stem, index, article, reason)
    norm_source, norm_to_raw, raw, head_hits, page_marks, headlines = ctx
    tail = norm_text[-PROBE_CHARS:].strip() if len(norm_text) > PROBE_CHARS else norm_text.strip()
    if not tail:
        row["verdict"], row["snippet"] = "no-match", "(empty full_text)"
        return row
    hit = locate_query(norm_source, tail)
    if hit is None:
        row["verdict"], row["snippet"] = "no-match", f"tail: …{tail[-50:]}"
        return row
    cut = hit["end"]

    # Confidence: the article's opening words should sit roughly its own
    # length before the cut. Way off (or not found, or after the cut) and
    # this may be the wrong instance of the tail -- listings, TOC blurbs.
    span = len(norm_text)
    head_hit = head_hits[index]
    if span >= 120 and head_hit is not None:
        head_start = head_hit["start"]
        if head_start > cut:
            row["confidence"] = "low: article starts after the cut"
        elif abs((cut - head_start) - span) > 0.35 * span:
            row["confidence"] = "low: opening words not where expected"
    elif span >= 120:
        row["confidence"] = "low: opening words not found"

    # Bound the "missing" window by the nearest of: another article's
    # opening words (past the cut), the next page marker, or EOF.
    bounds = [h["start"] for j, h in enumerate(head_hits) if j != index and h and h["start"] > cut]
    bounds.extend(pm for pm in page_marks if pm > cut)
    bound = min(bounds) if bounds else len(norm_source)
    cut_raw = norm_to_raw[cut] if cut < len(norm_to_raw) else len(raw)
    bound_raw = norm_to_raw[bound] if bound < len(norm_to_raw) else len(raw)
    missing = bound_raw - cut_raw
    row["missing"] = missing

    if reason == "continuation marker at end":
        # Truncated by construction: the extraction kept the jump pointer
        # but not the jumped text, which lives pages later -- unmeasured.
        row["verdict"] = "truncated"
        row["snippet"] = "ends on a 'continued on page …' pointer; jumped text not measured"
    else:
        verdict, lead, measured = classify_window(raw[cut_raw:bound_raw], headlines,
                                                  article.get("full_text", ""))
        row["verdict"], row["snippet"] = verdict, lead[:70]
        row["missing"] = missing if measured else None

    if row["confidence"] == "low: article starts after the cut":
        # The tail matched an earlier copy of the text (a listing, a blurb),
        # so this window may belong to something else entirely.
        row["verdict"] = "ambiguous"
    if row["confidence"] != "ok":
        row["reason"] = f"{reason} ({row['confidence']})"
    return row


def audit_issue(stem, audit_all=False):
    issue = load_json(ISSUES_DIR / f"{stem}.json")
    articles = issue.get("articles", [])
    indices = [i for i, a in enumerate(articles)
               if audit_all or looks_truncated(a.get("full_text", ""))]
    if not indices:
        return []

    text_path = TEXT_DIR / f"{stem}.txt"
    if not text_path.exists():
        rows = []
        for i in indices:
            row = new_row(stem, i, articles[i], looks_truncated(articles[i].get("full_text", "")) or "—")
            row["verdict"] = "no source"
            rows.append(row)
        return rows

    raw = text_path.read_text(errors="replace")
    norm_source, norm_to_raw = normalize_with_offsets(raw)
    norm_texts = [normalize_for_compare(a.get("full_text", "")) for a in articles]
    # Opening-words positions for every article in the issue: used as both
    # the wrong-instance guard and the missing-window bounds. Fuzzy, like
    # the tails -- OCR drift hides many exact openings.
    head_hits = []
    for nt in norm_texts:
        probe = nt[:PROBE_CHARS].strip()
        head_hits.append(locate_query(norm_source, probe) if len(probe) >= 20 else None)
    page_marks = [bisect.bisect_left(norm_to_raw, m.start())
                  for m in PAGE_HEADER_RE.finditer(raw)]
    headlines = [" ".join(filter(None, (a.get("kicker", ""), a.get("headline", ""))))
                 for a in articles]
    ctx = (norm_source, norm_to_raw, raw, head_hits, page_marks, headlines)

    rows = []
    for i in indices:
        reason = looks_truncated(articles[i].get("full_text", "")) or "—"
        rows.append(audit_one(stem, i, articles[i], reason, norm_texts[i], ctx))
    return rows


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

VERDICTS = ["truncated", "complete", "ambiguous", "no-match", "no source"]


def md_cell(s):
    return s.replace("|", "\\|")


def fmt_missing(row):
    return f"{row['missing']:,}" if row["missing"] is not None else "—"


def render_markdown(rows, audit_all):
    truncated = [r for r in rows if r["verdict"] == "truncated"]
    ambiguous = [r for r in rows if r["verdict"] == "ambiguous"]
    complete = [r for r in rows if r["verdict"] == "complete"]
    no_match = [r for r in rows if r["verdict"] == "no-match"]
    no_source = [r for r in rows if r["verdict"] == "no source"]

    lines = []
    lines.append("# Uplink truncation audit\n")
    lines.append(
        "Measured check of report.py's possibly-truncated flags against each "
        "issue's OCR source text (`text/*.txt`). `missing` is source characters "
        "between the article's last matched words and the next article's opening "
        "words, a page marker, or the end of the file -- an upper bound on lost "
        "text, since the window can include ads or page furniture. `complete` "
        "verdicts are false alarms: genuinely short items, or cuts followed "
        "only by other page content. Two-column OCR means a small residue lands "
        "in `ambiguous`/`no-match` -- eyeball their snippets before trusting "
        "the totals. Generated by `uv run python src/truncation_audit.py`.\n"
    )

    lines.append("## Summary\n")
    scope = "every article" if audit_all else "report-flagged articles"
    lines.append(f"- Audited: {len(rows)} {scope} across {len({r['stem'] for r in rows})} issue(s)")
    if audit_all:
        newly = [r for r in truncated if r["reason"] == "—"]
        lines.append(f"- Truncated without a report.py flag (new finds): {len(newly)}")
    lines.append(f"- Confirmed truncated: {len(truncated)}")
    if truncated:
        total = sum(r["missing"] or 0 for r in truncated)
        lines.append(f"- Source chars missing across truncated articles: {total:,}")
    lines.append(f"- Confirmed complete (false alarms): {len(complete)}")
    lines.append(f"- Ambiguous -- eyeball the snippet: {len(ambiguous)}")
    lines.append(f"- Tail not found in source: {len(no_match)}")
    lines.append(f"- No source text for issue: {len(no_source)}")
    lines.append("")

    by_reason = defaultdict(lambda: defaultdict(int))
    for r in rows:
        by_reason[r["reason"].split(" (")[0]][r["verdict"]] += 1
    lines.append("| reason | " + " | ".join(VERDICTS) + " |")
    lines.append("|---|" + "---|" * len(VERDICTS))
    for reason in sorted(by_reason):
        cells = [str(by_reason[reason].get(v, 0)) for v in VERDICTS]
        lines.append(f"| {reason} | " + " | ".join(cells) + " |")
    lines.append("")

    if truncated:
        lines.append("## Confirmed truncated — re-extraction worklist\n")
        lines.append("| issue | article | reason | text chars | missing | what follows the cut |")
        lines.append("|---|---|---|---|---|---|")
        ordered = sorted(truncated, key=lambda r: (r["missing"] is None, -(r["missing"] or 0)))
        for r in ordered:
            lines.append(f"| {r['stem']} | [{r['index']}] {md_cell(r['headline'][:60])} "
                         f"| {r['reason']} | {r['text_chars']} | {fmt_missing(r)} "
                         f"| {md_cell(r['snippet'])} |")
        lines.append("")
        stems = defaultdict(int)
        for r in truncated:
            stems[r["stem"]] += r["missing"] or 0
        by_total = sorted(stems, key=lambda s: -stems[s])
        lines.append("Re-extract, worst issues first:\n")
        lines.append("```")
        lines.append("uv run python src/extract_articles.py " + " ".join(by_total))
        lines.append("```")
        lines.append("")

    if ambiguous:
        lines.append(f"## Ambiguous — eyeball before counting ({len(ambiguous)})\n")
        lines.append("| issue | article | reason | text chars | window | what follows the cut |")
        lines.append("|---|---|---|---|---|---|")
        for r in sorted(ambiguous, key=lambda r: -(r["missing"] or 0)):
            lines.append(f"| {r['stem']} | [{r['index']}] {md_cell(r['headline'][:60])} "
                         f"| {r['reason']} | {r['text_chars']} | {fmt_missing(r)} "
                         f"| {md_cell(r['snippet'])} |")
        lines.append("")

    if complete:
        lines.append(f"## Confirmed complete — false alarms ({len(complete)})\n")
        lines.append(f"<details><summary>{len(complete)} flagged article(s) that measured fine</summary>\n")
        by_stem = defaultdict(list)
        for r in complete:
            by_stem[r["stem"]].append(r)
        for stem in sorted(by_stem):
            entries = ", ".join(
                f"[{r['index']}] {r['headline'][:40]}" for r in sorted(by_stem[stem], key=lambda r: r["index"])
            )
            lines.append(f"- **{stem}**: {entries}")
        lines.append("\n</details>\n")

    if no_match:
        lines.append(f"## Tail not found in source ({len(no_match)})\n")
        lines.append("OCR drift or an extraction that rewrote the ending; grep the tail manually:\n")
        for r in no_match:
            lines.append(f"- **{r['stem']}** [{r['index']}] {r['headline'][:60]} ({r['reason']}) — {md_cell(r['snippet'])}")
        lines.append("")

    if no_source:
        lines.append(f"## No source text ({len(no_source)})\n")
        for r in no_source:
            lines.append(f"- **{r['stem']}** [{r['index']}] {r['headline'][:60]}")
        lines.append("")

    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(
        description="Measure possibly-truncated articles against the OCR source")
    parser.add_argument("--all", action="store_true",
                        help="Audit every article, not just report-flagged ones")
    parser.add_argument("--issue", help="Print JSON detail for a single issue stem, e.g. 2006_11")
    args = parser.parse_args()

    if args.issue:
        rows = audit_issue(args.issue, audit_all=args.all)
        print(json.dumps(rows, indent=2))
        return

    stems = sorted(p.stem for p in ISSUES_DIR.glob("*.json"))
    rows = []
    for stem in stems:
        rows.extend(audit_issue(stem, audit_all=args.all))

    REPORTS_DIR.mkdir(exist_ok=True)
    (REPORTS_DIR / "truncation_audit.md").write_text(render_markdown(rows, args.all))

    verdicts = defaultdict(int)
    for r in rows:
        verdicts[r["verdict"]] += 1
    print(f"Audited {len(rows)} article(s) across {len({r['stem'] for r in rows})} issue(s)")
    print("Verdicts: " + ", ".join(f"{v} {verdicts[v]}" for v in VERDICTS))
    print(f"Wrote {REPORTS_DIR / 'truncation_audit.md'}")


if __name__ == "__main__":
    main()