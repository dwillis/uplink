#!/usr/bin/env python3
"""
Two-stage re-extraction of articles from text/*.txt, replacing the single-call
approach in convert_to_json.py that silently truncates output on long issues.

Stage A (inventory): one small-output LLM call per issue that enumerates every
editorial item (headline, byline, approximate location, first/last words) --
never truncates because the response is just a manifest, not full article text.

Stage B (extract): one LLM call per article, given only that article's slice
of the issue text plus its inventory anchors, asking for a verbatim
reconstruction. Output per call is a few KB, so truncation isn't a factor.

Assemble: merges Stage A + Stage B results into issues/{stem}.json (schema
v2), preserving existing summary/keywords for articles that already had them
via fuzzy headline matching.

Usage:
    uv run python src/extract_articles.py --from-report          # red+yellow issues
    uv run python src/extract_articles.py 2001_07 1994_05        # explicit stems
    uv run python src/extract_articles.py --all                  # every issue
    uv run python src/extract_articles.py 2001_07 --stage inventory
    uv run python src/extract_articles.py 2001_07 --stage extract
    uv run python src/extract_articles.py 2001_07 --assemble-only
    uv run python src/extract_articles.py --from-report --dry-run
    uv run python src/extract_articles.py --all --repair --batch # only articles that fail the source check
    uv run python src/extract_articles.py --all --refresh-verified
    uv run python src/extract_articles.py 2001_07 --model qwen3.5:35b
"""

import argparse
import difflib
import json
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import llm

from fidelity import MIN_SUPPORT, IssueSource, merge_others, missing_bylines, problems, tokens
from pipeline_common import DATA_DIR, ISSUES_DIR, WORK_DIR, is_continuation_fragment, parse_text_pages

INVENTORY_DIR = WORK_DIR / "inventory"
ARTICLES_DIR = WORK_DIR / "articles"
# Article id -> why. Corrected by hand from the page scans because the OCR
# text is wrong, so the source comparison can't judge them. Nothing here or in
# recover_orphans.py may replace them.
SCAN_CORRECTED_PATH = DATA_DIR / "scan_corrected.json"

DEFAULT_MODEL = "anthropic/claude-sonnet-4-6"

INVENTORY_SYSTEM_PROMPT = """\
You are cataloging the contents of one issue of a journalism newsletter from \
its OCR-extracted text. List EVERY distinct editorial item in reading order, \
including short items, sidebars, and one-paragraph notices -- not just the \
main feature articles.

For each item, identify:
- headline: its title or heading as printed (verbatim)
- kicker: a short section label printed above the headline, if any (e.g. "TEST SCORES"); empty string if none
- byline: the author name and/or affiliation line(s) as printed, verbatim; empty string if none
- first_words: the first ~10 words of the item's body text, verbatim
- last_words: the last ~10 words of the item's body text, verbatim -- follow \
any "continued on page X" jump to find the true ending
- kind: one of "article", "column", "listing", "masthead", "ad", "toc"

Classify mastheads, subscription/contact boxes, conference ads, and \
tables-of-contents as their own kind rather than skipping them, so the \
inventory accounts for all of the text.

Return JSON only, matching the schema."""

INVENTORY_SCHEMA = {
    "type": "object",
    "properties": {
        "articles": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "headline": {"type": "string"},
                    "kicker": {"type": "string"},
                    "byline": {"type": "string"},
                    "first_words": {"type": "string"},
                    "last_words": {"type": "string"},
                    "kind": {
                        "type": "string",
                        "enum": ["article", "column", "listing", "masthead", "ad", "toc"],
                    },
                },
                "required": ["headline", "first_words", "last_words", "kind"],
            },
        }
    },
    "required": ["articles"],
}

EXTRACT_SYSTEM_PROMPT = """\
Reconstruct the complete, verbatim text of ONE article from OCR-extracted \
newsletter text. You are given the full issue text and a description of \
where this article begins and ends.

Rules:
- Join words split by line-end hyphenation (e.g. "medio- cre" -> "mediocre")
- Remove page headers, page numbers, and running footers
- If the article jumps to a "continued on page X" section, join that text in
- Do not summarize, paraphrase, or omit any part of the article
- Do not include unrelated headlines, bylines, or captions from other articles
- Extract the author's name, affiliation (publication or organization), and
  job title as separate fields if determinable from the byline

Return JSON only, matching the schema."""

EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "full_text": {"type": "string"},
        "author_name": {"type": "string"},
        "affiliation": {"type": "string"},
        "author_title": {"type": "string"},
    },
    "required": ["full_text"],
}


def call_with_retry(fn, retries=5, base_delay=5):
    """Retry on transient API errors (rate limits, overload) with exponential backoff."""
    for attempt in range(retries):
        try:
            return fn()
        except Exception as e:
            msg = str(e)
            transient = "429" in msg or "rate_limit" in msg or "overloaded" in msg.lower() or "529" in msg
            if not transient or attempt == retries - 1:
                raise
            delay = base_delay * (2 ** attempt)
            print(f"[retry in {delay}s: {msg[:80]}]", end=" ", flush=True)
            time.sleep(delay)


def normalize(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def anchor_found(anchor, haystack):
    """Fuzzy-locate a short anchor phrase inside a larger text (OCR-tolerant)."""
    anchor_n = normalize(anchor)
    haystack_n = normalize(haystack)
    if not anchor_n:
        return False
    if anchor_n in haystack_n:
        return True
    words = anchor_n.split()
    if len(words) < 4:
        return False
    # slide a window and accept a high fuzzy ratio -- handles minor OCR noise
    window = len(anchor_n)
    step = max(1, window // 4)
    for i in range(0, max(1, len(haystack_n) - window), step):
        chunk = haystack_n[i:i + window + 20]
        if difflib.SequenceMatcher(None, anchor_n, chunk).ratio() >= 0.7:
            return True
    return False


def issue_full_text(stem):
    return "\n\n".join(parse_text_pages(stem))


def run_inventory(stem, model, force=False):
    out_path = INVENTORY_DIR / f"{stem}.json"
    if out_path.exists() and not force:
        return json.loads(out_path.read_text())

    text = issue_full_text(stem)
    if not text.strip():
        print(f"  [SKIP] {stem}: no text")
        return None

    response = call_with_retry(lambda: model.prompt(text, system=INVENTORY_SYSTEM_PROMPT, schema=INVENTORY_SCHEMA))
    inventory = json.loads(response.text())

    # An article the inventory misses is lost for good, so check it against
    # the names signed in the source and ask once more if any are absent.
    missing = missing_bylines(text, [i.get("byline", "") for i in inventory.get("articles", [])])
    if missing:
        retry = call_with_retry(lambda: model.prompt(
            f"{text}\n\n--- END OF ISSUE ---\nA previous inventory missed the items signed by these "
            f"names: {', '.join(missing)}. List every item in the whole issue, including theirs.",
            system=INVENTORY_SYSTEM_PROMPT, schema=INVENTORY_SCHEMA))
        second = json.loads(retry.text())
        still = missing_bylines(text, [i.get("byline", "") for i in second.get("articles", [])])
        if len(still) < len(missing):
            inventory, missing = second, still
        if missing:
            print(f"  [WARN] {stem}: signed in source but not inventoried: {', '.join(missing)}")

    for item in inventory.get("articles", []):
        found_first = anchor_found(item.get("first_words", ""), text)
        found_last = anchor_found(item.get("last_words", ""), text)
        item["unverified"] = not (found_first and found_last)

    INVENTORY_DIR.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(inventory, indent=2) + "\n")
    n = len(inventory.get("articles", []))
    unverified = sum(1 for i in inventory["articles"] if i["unverified"])
    print(f"  [OK] {stem}: {n} item(s) in inventory, {unverified} unverified")
    return inventory


CONTINUATION_JUMP_RE = re.compile(r"continued on page|see .*page \d|cont'?d", re.IGNORECASE)


def _find_in_original(text, norm_text, anchor_norm, search_from_orig=0):
    """Find a normalized anchor's approximate position in the ORIGINAL text.

    normalize() collapses whitespace, so an index into norm_text drifts from
    the true offset in `text` -- by hundreds of characters in a long OCR'd
    issue. Searching the original text directly (allowing free whitespace
    between words) avoids that drift instead of just adding a fixed buffer.
    """
    if not anchor_norm:
        return -1
    words = anchor_norm.split()
    if not words:
        return -1
    pattern = r"\s+".join(re.escape(w) for w in words[:8])
    m = re.search(pattern, text[search_from_orig:], re.IGNORECASE)
    if m:
        return search_from_orig + m.start()
    return -1


def slice_around_anchors(text, first_words, last_words):
    """Return a bounded slice of the issue text likely to contain one article.

    Falls back to the whole text if anchors can't be located -- Stage B still
    benefits from the first/last-word instructions even without a tight slice.
    """
    start_anchor = normalize(first_words)
    end_anchor = normalize(last_words)

    start_idx = _find_in_original(text, None, start_anchor)
    if start_idx == -1:
        return text  # let the model search the whole issue

    char_start = max(0, start_idx - 200)

    # A short or "continued on page N" anchor means Stage A likely didn't
    # capture the true ending -- give the model the rest of the issue
    # instead of a tight window it might get cut off within.
    unreliable_anchor = len(end_anchor.split()) <= 4 or CONTINUATION_JUMP_RE.search(last_words or "")

    end_idx = -1 if unreliable_anchor else _find_in_original(text, None, end_anchor, start_idx)
    if end_idx != -1 and end_idx > start_idx:
        char_end = min(len(text), end_idx + len(last_words or "") + 500)
    else:
        # Anchor not found at all (as opposed to found-but-unreliable) --
        # rather than guess a window size, give the rest of the issue.
        char_end = len(text)
    return text[char_start:char_end]


MIN_GOOD_LENGTH = 400  # matches report.py's "very short" truncation threshold


def existing_good_articles(stem):
    """Articles already in issues/{stem}.json with substantial, non-truncated
    full_text, keyed by normalized headline -- used to skip re-extracting
    content that's already good rather than reprocessing every issue from
    scratch. Length and a clean ending aren't enough (an abridgement has
    both), so the wording must also hold up against the source."""
    from report import looks_truncated

    issue_path = ISSUES_DIR / f"{stem}.json"
    if not issue_path.exists():
        return {}
    old_articles = json.loads(issue_path.read_text()).get("articles", [])
    good = {}
    for a, score in zip(old_articles, IssueSource(stem).score_all(old_articles)):
        full_text = a.get("full_text", "")
        if len(full_text) >= MIN_GOOD_LENGTH and not looks_truncated(full_text) and not problems(score):
            norm = re.sub(r"[^a-z0-9 ]", "", a.get("headline", "").lower()).strip()
            good[norm] = a
    # Sidebars often share a heading ("readme.txt", "Links"), so a repeated
    # headline can't say which one the text belongs to.
    repeated = Counter(re.sub(r"[^a-z0-9 ]", "", a.get("headline", "").lower()).strip() for a in old_articles)
    return {norm: a for norm, a in good.items() if repeated[norm] == 1}


def run_extract(stem, model, force=False):
    inv_path = INVENTORY_DIR / f"{stem}.json"
    if not inv_path.exists():
        print(f"  [SKIP] {stem}: no inventory, run --stage inventory first")
        return

    inventory = json.loads(inv_path.read_text())
    text = issue_full_text(stem)
    out_dir = ARTICLES_DIR / stem
    out_dir.mkdir(parents=True, exist_ok=True)

    items = [
        item for item in inventory.get("articles", [])
        if item.get("kind") in ("article", "column", "listing")
    ]
    good_by_headline = {} if force else existing_good_articles(stem)
    repeated = Counter(item["headline"] for item in items)
    good_headlines = list(good_by_headline.keys())

    for idx, item in enumerate(items):
        out_path = out_dir / f"{idx:02d}.json"
        if out_path.exists() and not force:
            continue

        norm = re.sub(r"[^a-z0-9 ]", "", item["headline"].lower()).strip()
        match = (difflib.get_close_matches(norm, good_headlines, n=1, cutoff=0.85)
                 if repeated[item["headline"]] == 1 else [])
        if match:
            old = good_by_headline[match[0]]
            out_path.write_text(json.dumps({
                "full_text": old.get("full_text", ""),
                "author_name": old.get("author_name", ""),
                "affiliation": old.get("affiliation", ""),
                "author_title": old.get("author_title", ""),
                "headline": item["headline"],
                "kicker": item.get("kicker", ""),
                "unverified": False,
                "reused": True,
            }, indent=2) + "\n")
            print(f"  [{idx + 1}/{len(items)}] {item['headline'][:60]}... (reusing existing text)")
            continue

        slice_text = slice_around_anchors(text, item["first_words"], item["last_words"])
        last_words = item.get("last_words", "")
        unreliable_end = len(normalize(last_words).split()) <= 4 or CONTINUATION_JUMP_RE.search(last_words or "")
        end_hint = (
            f"Article ends: \"{last_words}\" -- this hint may be incomplete or approximate. "
            f"If the article's content clearly continues past that point on the same topic, "
            f"keep going until you reach a natural conclusion, a byline/headline for a "
            f"different article, or the end of the provided text."
            if unreliable_end else
            f"Article ends: \"{last_words}\""
        )
        prompt = (
            f"Headline: {item['headline']}\n"
            f"Byline: {item.get('byline', '')}\n"
            f"Article begins: \"{item['first_words']}\"\n"
            f"{end_hint}\n\n"
            f"--- ISSUE TEXT (may include other articles; extract only this one) ---\n\n"
            f"{slice_text}"
        )
        print(f"  [{idx + 1}/{len(items)}] {item['headline'][:60]}...", end=" ", flush=True)
        try:
            response = call_with_retry(lambda: model.prompt(prompt, system=EXTRACT_SYSTEM_PROMPT, schema=EXTRACT_SCHEMA))
            result = json.loads(response.text())
        except Exception as e:
            print(f"ERROR: {e}")
            continue

        full_text = result["full_text"] = strip_heading(result.get("full_text", ""), item["headline"])
        # An unreliable end anchor means the model was told to use its own
        # judgment on where to stop, so requiring the (bad) anchor to appear
        # at the end would just penalize a correct, longer extraction.
        ends_ok = (
            True if unreliable_end or not last_words
            else anchor_found(last_words, full_text[-300:])
        )
        result["headline"] = item["headline"]
        result["kicker"] = item.get("kicker", "")
        result["unverified"] = not ends_ok

        out_path.write_text(json.dumps(result, indent=2) + "\n")
        print(f"OK ({len(full_text)} chars{'' if ends_ok else ', UNVERIFIED ending'})")
        time.sleep(0.3)


def strip_heading(text, headline):
    """Drop the headline (and the byline line under it) when the model repeats
    them at the top of full_text; both have their own fields."""
    lines = text.strip().split("\n")
    if not headline or tokens(lines[0]) != tokens(headline):
        return text.strip()
    rest = "\n".join(lines[1:]).strip()
    first, _, after = rest.partition("\n")
    if re.match(r"By [A-Z]", first) and len(first) < 120 and after.strip():
        rest = after.strip()
    return rest or text.strip()


def repair_prompt(source, article, item, previous=None):
    """Prompt to re-extract one article from the whole issue. `previous` is
    the score of a failed attempt, whose skipped passages are listed."""
    prompt = (
        f"Headline: {article['headline']}\n"
        f"Byline: {item.get('byline') or article.get('author_name', '')}\n"
        f"Article begins: \"{item.get('first_words', '')}\"\n"
        f"Article ends (approximate): \"{item.get('last_words', '')}\"\n"
        f"The article may be split across several pages; include every part, in order. "
        f"Never abridge or use an ellipsis for text you skipped.\n\n"
        f"--- ISSUE TEXT (includes other articles; extract only this one) ---\n\n{source.text}"
    )
    if previous:
        skipped = "\n".join(f"- {g[:300]}" for g in previous["gaps"][:6])
        prompt += (f"\n\n--- END OF ISSUE TEXT ---\nA previous attempt was not a complete verbatim copy: "
                   f"{'; '.join(problems(previous))}. Skipped passages (some may belong to other items or ads; "
                   f"include only this article's):\n{skipped}")
    return prompt


def extract_threaded(prompts, model_name, workers):
    """Run Stage B prompts in parallel; returns a result dict or Exception for each."""
    model = llm.get_model(model_name)

    def run(prompt):
        try:
            return json.loads(call_with_retry(
                lambda: model.prompt(prompt, system=EXTRACT_SYSTEM_PROMPT, schema=EXTRACT_SCHEMA)).text())
        except Exception as e:
            return e

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(run, prompts))


def extract_batched(prompts, model_name, system=EXTRACT_SYSTEM_PROMPT, schema=EXTRACT_SCHEMA):
    """Same, through the Anthropic Message Batches API: half the price, and
    not subject to the account's concurrent-connection limit."""
    import anthropic  # installed with llm-anthropic

    client = anthropic.Anthropic(api_key=llm.get_key("", "anthropic", "ANTHROPIC_API_KEY"))
    batch = client.messages.batches.create(requests=[{
        "custom_id": str(n),
        "params": {
            "model": model_name.removeprefix("anthropic/"),
            "max_tokens": 16000,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
            "tools": [{"name": "record", "description": "Record the result", "input_schema": schema}],
            "tool_choice": {"type": "tool", "name": "record"},
        },
    } for n, prompt in enumerate(prompts)])
    print(f"  batch {batch.id}: {len(prompts)} request(s)", flush=True)
    while batch.processing_status != "ended":
        time.sleep(15)
        batch = client.messages.batches.retrieve(batch.id)
    out = [RuntimeError("no result returned")] * len(prompts)
    for entry in client.messages.batches.results(batch.id):
        n = int(entry.custom_id)
        if entry.result.type != "succeeded":
            out[n] = RuntimeError(f"batch request {entry.result.type}")
            continue
        message = entry.result.message
        block = next((c for c in message.content if c.type == "tool_use"), None)
        if message.stop_reason == "max_tokens" or block is None:
            out[n] = RuntimeError(f"incomplete response ({message.stop_reason})")
        else:
            out[n] = block.input
    return out


def scan_corrected():
    """{article id: reason} for the articles no script may overwrite."""
    return json.loads(SCAN_CORRECTED_PATH.read_text()) if SCAN_CORRECTED_PATH.exists() else {}


def is_improvement(old, new):
    """Accept a repair only if it recovers source wording without paraphrasing
    or absorbing neighbouring articles."""
    if new["support"] is None or new["support"] < MIN_SUPPORT or new["shared"] > max(0.15, old["shared"]):
        return False
    old_words = old["words"] * (old["support"] or 0)
    new_words = new["words"] * new["support"]
    if len(problems(new)) < len(problems(old)):
        return new_words >= 0.9 * old_words
    return new_words > 1.1 * old_words and len(problems(new)) <= len(problems(old))


def repair(stems, model_name, workers, batch=False, dry_run=False):
    """Re-extract only the articles that fail the source check, in place."""
    from truncation_audit import audit_issue

    protected = scan_corrected()
    jobs = []
    for stem in stems:
        articles = json.loads((ISSUES_DIR / f"{stem}.json").read_text())["articles"]
        source = IssueSource(stem)
        covers = [source.covered([a.get("full_text", "")]) for a in articles]
        cut = {row["index"] for row in audit_issue(stem)
               if row["verdict"] == "truncated" and row["confidence"] == "ok"}
        inv_path = INVENTORY_DIR / f"{stem}.json"
        items = json.loads(inv_path.read_text())["articles"] if inv_path.exists() else []
        for i, article in enumerate(articles):
            if article.get("id") in protected:
                print(f"  [PROTECTED] {stem}[{i}] {article['headline'][:55]} -- corrected from the scan")
                continue
            others = merge_others(covers, i)
            score = source.score(article.get("full_text", ""), others)
            reasons = problems(score) + (["truncation audit"] if i in cut else [])
            if reasons:
                same = [it for it in items if it["headline"] == article["headline"]]
                nth = sum(a["headline"] == article["headline"] for a in articles[:i])
                item = same[nth] if nth < len(same) else {}
                jobs.append((stem, i, article, score, reasons, item, source, others))
    print(f"{len(jobs)} article(s) to repair in {len({j[0] for j in jobs})} issue(s)", flush=True)
    if dry_run:
        for stem, i, article, _, reasons, *_ in jobs:
            print(f"  {stem}[{i}] {article['headline'][:55]} -- {'; '.join(reasons)}")
        return

    best = {}
    todo = {n: None for n in range(len(jobs))}  # job number -> score of its failed attempt
    for attempt in (1, 2):
        numbers = list(todo)
        prompts = [repair_prompt(jobs[n][6], jobs[n][2], jobs[n][5], todo[n]) for n in numbers]
        results = extract_batched(prompts, model_name) if batch else extract_threaded(prompts, model_name, workers)
        todo = {}
        for n, result in zip(numbers, results):
            if isinstance(result, Exception):
                print(f"  [ERROR] {jobs[n][0]}[{jobs[n][1]}] attempt {attempt}: {str(result)[:150]}", flush=True)
                todo[n] = None
                continue
            score = jobs[n][6].score(result.get("full_text", ""), jobs[n][7])
            if n not in best or len(problems(score)) < len(problems(best[n][1])):
                best[n] = (result, score)
            if problems(score):
                todo[n] = score
        if not todo:
            break

    accepted = {}
    for n, (stem, i, article, old, *_) in enumerate(jobs):
        if n not in best:
            continue
        result, new = best[n]
        ok = is_improvement(old, new)
        left = "; still: " + "; ".join(problems(new)) if problems(new) else ""
        print(f"  [{'FIXED' if ok else 'KEPT OLD'}] {stem}[{i}] {article['headline'][:45]}: "
              f"{old['words']} -> {new['words']} words{left}", flush=True)
        if ok:
            accepted.setdefault(stem, []).append((i, result, new))

    for stem, fixes in accepted.items():
        path = ISSUES_DIR / f"{stem}.json"
        data = json.loads(path.read_text())
        for i, result, new in fixes:
            a = data["articles"][i]
            a["full_text"] = strip_heading(result["full_text"], a["headline"])
            for key in ("author_name", "affiliation", "author_title"):
                a[key] = a.get(key) or result.get(key, "")
            # Derived from the old text; the backfill scripts regenerate these.
            a.update(summary="", keywords=[], topics=[], technologies=[])
            a["provenance"] = {"extracted_by": model_name, "extracted_at": date.today().isoformat(),
                               "verified": not problems(new)}
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n")
        tmp.replace(path)
    print(f"Fixed {sum(map(len, accepted.values()))} of {len(jobs)}")


def refresh_verified(stems):
    """Recompute provenance.verified from the source comparison."""
    changed = 0
    for stem in stems:
        path = ISSUES_DIR / f"{stem}.json"
        data = json.loads(path.read_text())
        dirty = False
        for a, score in zip(data["articles"], IssueSource(stem).score_all(data["articles"])):
            verified = not problems(score)
            prov = a.setdefault("provenance", {})
            if prov.get("verified") != verified:
                prov["verified"] = verified
                changed += 1
                dirty = True
        if dirty:
            path.write_text(json.dumps(data, indent=2) + "\n")
    print(f"verified changed on {changed} article(s)")


def assemble(stem, model_name=DEFAULT_MODEL):
    """Merge work/inventory + work/articles into issues/{stem}.json (schema v2)."""
    issue_path = ISSUES_DIR / f"{stem}.json"
    old_data = json.loads(issue_path.read_text()) if issue_path.exists() else {}
    old_articles = old_data.get("articles", [])

    inv_path = INVENTORY_DIR / f"{stem}.json"
    art_dir = ARTICLES_DIR / stem
    if not inv_path.exists() or not art_dir.exists():
        print(f"  [SKIP] {stem}: missing inventory or extracted articles")
        return False

    inventory = json.loads(inv_path.read_text())
    items = [
        item for item in inventory.get("articles", [])
        if item.get("kind") in ("article", "column", "listing")
    ]

    # Each old article is handed out once, in order, so that items sharing a
    # heading don't all inherit the same id and metadata.
    old_by_norm_headline = {}
    for a in old_articles:
        norm = re.sub(r"[^a-z0-9 ]", "", a.get("headline", "").lower()).strip()
        old_by_norm_headline.setdefault(norm, []).append(a)

    protected = scan_corrected()
    new_articles = []
    for idx, item in enumerate(items):
        art_path = art_dir / f"{idx:02d}.json"
        if not art_path.exists():
            continue
        extracted = json.loads(art_path.read_text())

        norm = re.sub(r"[^a-z0-9 ]", "", item["headline"].lower()).strip()
        available = [h for h, left in old_by_norm_headline.items() if left]
        match = difflib.get_close_matches(norm, available, n=1, cutoff=0.85)
        old_article = old_by_norm_headline[match[0]].pop(0) if match else {}

        if is_continuation_fragment(item) and new_articles:
            # Tail of an earlier article that jumped to a later page --
            # append its text to that article instead of listing it
            # separately. The parent isn't always the immediately preceding
            # entry (other short items can be interleaved and may have
            # scrolled far back), so search the whole issue: prefer a
            # quoted title shared between the fragment and a candidate
            # headline (e.g. "From page four: 'Foo' (continued)" -> "...
            # 'Foo'"), falling back to word overlap, then the most recent
            # article if nothing matches at all.
            fragment_text = item["headline"] + " " + item.get("kicker", "")
            quoted = re.findall(r"'([^']{4,})'", fragment_text)
            best, best_score = new_articles[-1], 0
            for candidate in new_articles:
                score = 0
                if any(q.lower() in candidate["headline"].lower() for q in quoted):
                    score += 100
                fragment_words = set(re.findall(r"[a-z0-9]{4,}", fragment_text.lower()))
                candidate_words = set(re.findall(r"[a-z0-9]{4,}", candidate["headline"].lower()))
                score += len(fragment_words & candidate_words)
                if score > best_score:
                    best, best_score = candidate, score
            if best.get("id") in protected:
                continue
            best["full_text"] = best["full_text"].rstrip() + "\n\n" + extracted.get("full_text", "").lstrip()
            best["provenance"]["verified"] = best["provenance"]["verified"] and not extracted.get("unverified", False)
            continue

        if old_article.get("id") in protected:
            print(f"  [PROTECTED] {stem} {old_article['headline'][:55]} -- corrected from the scan")
            new_articles.append(old_article)
            continue

        reused = extracted.get("reused", False)
        merged = {
            "headline": item["headline"],
            "kicker": item.get("kicker", ""),
            "author_name": extracted.get("author_name") or old_article.get("author_name", ""),
            "author_title": extracted.get("author_title") or old_article.get("author_title", ""),
            "affiliation": extracted.get("affiliation") or old_article.get("affiliation", ""),
            "full_text": extracted.get("full_text", ""),
            "summary": old_article.get("summary", ""),
            "keywords": old_article.get("keywords", []),
            "topics": old_article.get("topics", []),
            "technologies": old_article.get("technologies", []),
            "provenance": {
                "extracted_by": old_article.get("provenance", {}).get("extracted_by", "pre-v2")
                                if reused else model_name,
                "extracted_at": old_article.get("provenance", {}).get("extracted_at", "")
                                if reused else date.today().isoformat(),
                "verified": not extracted.get("unverified", False),
            },
        }
        # Permanent identifiers are minted once (docs/src/mint-ids.mjs) and
        # must survive re-extraction of the issue.
        if old_article.get("id"):
            merged = {"id": old_article["id"], **merged}
        new_articles.append(merged)

    lost = {a.get("id") for a in old_articles} & set(protected) - {a.get("id") for a in new_articles}
    if lost:
        print(f"  [SKIP] {stem}: would drop protected article(s) {', '.join(sorted(lost))}; issue left unchanged")
        return False

    for a, score in zip(new_articles, IssueSource(stem).score_all(new_articles)):
        a["provenance"]["verified"] = a["provenance"]["verified"] and not problems(score)

    new_data = {
        "schema_version": 2,
        "year": old_data.get("year"),
        "month": old_data.get("month"),
        "articles": new_articles,
    }

    tmp_path = issue_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(new_data, indent=2) + "\n")
    tmp_path.replace(issue_path)
    print(f"  [ASSEMBLED] {stem}: {len(new_articles)} article(s) "
          f"({len(old_articles)} before)")
    return True


def stems_from_report():
    report_path = WORK_DIR.parent / "reports" / "report.json"
    data = json.loads(report_path.read_text())
    return sorted({r["stem"] for r in data["red"]} | {r["stem"] for r in data["yellow"]})


def all_stems():
    return sorted(p.stem for p in ISSUES_DIR.glob("*.json") if p.stem != "cleaned_stories")


def main():
    parser = argparse.ArgumentParser(description="Two-stage per-article re-extraction")
    parser.add_argument("stems", nargs="*", help="Issue stems to process, e.g. 2001_07")
    parser.add_argument("--from-report", action="store_true", help="Use red+yellow issues from reports/report.json")
    parser.add_argument("--all", action="store_true", help="Process every issue")
    parser.add_argument("--stage", choices=["inventory", "extract"], help="Run only one stage")
    parser.add_argument("--assemble-only", action="store_true", help="Only merge existing work/ output into issues/")
    parser.add_argument("--force", action="store_true", help="Re-run stages even if output exists")
    parser.add_argument("--dry-run", action="store_true", help="Print the stems that would be processed and exit")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"LLM model to use (default: {DEFAULT_MODEL})")
    parser.add_argument("--repair", action="store_true",
                        help="Re-extract, in place, only articles that fail the source comparison")
    parser.add_argument("--refresh-verified", action="store_true",
                        help="Recompute provenance.verified against the source (no LLM calls)")
    parser.add_argument("--workers", type=int, default=2, help="Parallel LLM calls for --repair (default: 2)")
    parser.add_argument("--batch", action="store_true",
                        help="Send --repair calls through the Anthropic Message Batches API")
    args = parser.parse_args()

    if args.from_report:
        stems = stems_from_report()
    elif args.all:
        stems = all_stems()
    elif args.stems:
        stems = args.stems
    else:
        parser.error("Provide stems, or use --from-report / --all")

    print(f"{len(stems)} issue(s): {', '.join(stems) if len(stems) <= 10 else stems[0] + ' .. ' + stems[-1]}")
    if args.refresh_verified:
        refresh_verified(stems)
        return
    if args.repair:
        repair(stems, args.model, args.workers, args.batch, args.dry_run)
        return
    if args.dry_run:
        for s in stems:
            print(f"  {s}")
        return

    model = None if args.assemble_only else llm.get_model(args.model)

    for stem in stems:
        print(f"=== {stem} ===")
        if args.assemble_only:
            assemble(stem, args.model)
            continue
        if args.stage in (None, "inventory"):
            run_inventory(stem, model, force=args.force)
        if args.stage in (None, "extract"):
            run_extract(stem, model, force=args.force)
        if args.stage is None:
            assemble(stem, args.model)


if __name__ == "__main__":
    main()
