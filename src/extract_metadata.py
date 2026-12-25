#!/usr/bin/env python3
"""
Enrich articles in issues/*.json with affiliation, topics, and technologies,
and migrate legacy author_title values that are actually affiliations.

Reads the topic taxonomy from data/taxonomy.json (the same file
docs/src/topics.mjs reads, so both sides can't drift) and a controlled
technology vocabulary from data/technologies.json.

Usage:
    uv run python src/extract_metadata.py               # only articles missing topics/technologies/affiliation
    uv run python src/extract_metadata.py --force        # redo all
    uv run python src/extract_metadata.py --issue 2001_07
    uv run python src/extract_metadata.py --dry-run
    uv run python src/extract_metadata.py --add-technologies   # batch re-read of long articles; only adds tags
    uv run python src/extract_metadata.py --model claude-haiku-4.5
"""

import argparse
import json
import re
import time

import llm

from pipeline_common import DATA_DIR, ISSUES_DIR

DEFAULT_MODEL = "claude-haiku-4.5"

TAXONOMY_PATH = DATA_DIR / "taxonomy.json"
TECHNOLOGIES_PATH = DATA_DIR / "technologies.json"
ALIASES_PATH = DATA_DIR / "technology_aliases.json"

DEFAULT_TECHNOLOGIES = [
    "SPSS", "SAS", "FoxPro", "Paradox", "dBase", "Access", "Excel",
    "Lotus 1-2-3", "Quattro Pro", "XDB", "ArcView", "ArcInfo", "MapInfo",
    "Atlas GIS", "SQL", "Visual Basic", "Perl", "9-track tape", "CD-ROM",
    "mainframe", "Nexis", "Internet", "World Wide Web", "FTP", "gopher",
    "modem/BBS",
]

def load_taxonomy():
    return json.loads(TAXONOMY_PATH.read_text())


def load_aliases():
    """Variant -> canonical map shared with src/normalize_technologies.py
    and docs/src/consolidate.mjs. A "" target means drop the tag."""
    if ALIASES_PATH.exists():
        return json.loads(ALIASES_PATH.read_text())
    return {}


def build_lookup(aliases, vocab):
    """Lowercase key -> canonical form. The vocabulary supplies canonical
    casing; explicit aliases override (same as normalize_technologies.py)."""
    lookup = {v.lower(): v for v in vocab}
    lookup.update(aliases)
    return lookup


def load_technologies():
    if TECHNOLOGIES_PATH.exists():
        return json.loads(TECHNOLOGIES_PATH.read_text())
    DATA_DIR.mkdir(exist_ok=True)
    TECHNOLOGIES_PATH.write_text(json.dumps(DEFAULT_TECHNOLOGIES, indent=2) + "\n")
    return DEFAULT_TECHNOLOGIES


def build_system_prompt(taxonomy, technologies):
    topic_lines = "\n".join(
        f"- {name}: {', '.join(keywords[:8])}" for name, keywords in taxonomy.items()
    )
    tech_list = ", ".join(technologies)
    return f"""\
You are tagging one article from a 1990s-2000s journalism newsletter about \
computer-assisted reporting. Given the headline, byline, and article text, \
return a JSON object with:

- author_name: the byline name, cleaned up (empty string if none)
- author_title: the author's JOB TITLE only, e.g. "database editor" \
(NOT a publication or organization name; empty string if unknown or if the \
byline only gives a publication)
- affiliation: the author's PUBLICATION or ORGANIZATION only, e.g. \
"The Oregonian" or "IRE and NICAR" (empty string if unknown)
- topics: an array of 1-3 topics from this exact list, most relevant first:
{topic_lines}
- technologies: an array of software, hardware, or data formats explicitly \
mentioned in the article. Prefer these canonical names when applicable: \
{tech_list}. Add other technologies verbatim (normalized casing) if \
mentioned but not in that list. Empty array if none mentioned.

Ignore contact lines such as "Jane Doe can be reached by e-mail at ..." when \
listing technologies: an address is not a technology the article discusses.

Return JSON only, matching the schema."""


def build_schema(taxonomy):
    return {
        "type": "object",
        "properties": {
            "author_name": {"type": "string"},
            "author_title": {"type": "string"},
            "affiliation": {"type": "string"},
            "topics": {
                "type": "array",
                "items": {"type": "string", "enum": list(taxonomy.keys()) + ["Other"]},
                "minItems": 1,
                "maxItems": 3,
            },
            "technologies": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["author_name", "author_title", "affiliation", "topics", "technologies"],
    }


def needs_metadata(article):
    # "technologies" is always added by enrichment (possibly as an empty
    # list) and "topics" always has >=1 entry per the schema, so presence
    # of both is a reliable completion marker. affiliation is legitimately
    # empty for many unsigned/listing items, so it can't be used here --
    # checking truthiness would reprocess those forever.
    return "technologies" not in article or not article.get("topics")


UNKNOWN_PLACEHOLDERS = {"unknown", "<unknown>", "n/a", "none", "null", "unavailable"}


def clean_field(value):
    """Treat literal placeholder text (some models emit '<UNKNOWN>' instead
    of an empty string) the same as genuinely empty."""
    value = (value or "").strip()
    return "" if value.lower() in UNKNOWN_PLACEHOLDERS else value


def normalize_technology(tech, lookup):
    stripped = tech.strip()
    key = stripped.lower()
    return lookup[key] if key in lookup else stripped


def build_prompt(article):
    return (
        f"Headline: {article.get('headline', '')}\n"
        f"Byline: {article.get('author_name', '')} "
        f"({article.get('author_title', '')})\n\n"
        f"{article.get('full_text', '')}"
    )


def enrich_article(model, schema, system_prompt, article, lookup):
    response = model.prompt(build_prompt(article), system=system_prompt, schema=schema)
    result = json.loads(response.text())
    result["author_name"] = clean_field(result.get("author_name"))
    result["author_title"] = clean_field(result.get("author_title"))
    result["affiliation"] = clean_field(result.get("affiliation"))
    seen = set()
    technologies = []
    for tech in result.get("technologies", []):
        canonical = normalize_technology(tech, lookup)
        if not canonical:
            continue
        key = canonical.lower()
        if key not in seen:
            seen.add(key)
            technologies.append(canonical)
    result["technologies"] = technologies
    return result


CONTACT_LINE_RE = re.compile(r"[^.\n]*\b(?:be reached|contact|e-?mail)\b[^\n]*@[^\n]*", re.IGNORECASE)


def is_named(tech, text, lookup):
    """True if the text, contact lines aside, contains the tag's name or one
    of its known variants as a whole word."""
    text = re.sub(r"(?<=\w)-\s+(?=[a-z])", "", CONTACT_LINE_RE.sub(" ", text))
    text = re.sub(r"\s+", " ", text)
    names = {tech} | {variant for variant, canonical in lookup.items() if canonical == tech}
    for name in names:
        # "Access", "Word", "Excel" and "Windows" are also ordinary words, so
        # a canonical name must match its own capitalization.
        flags = 0 if name == tech and tech[:1].isupper() else re.IGNORECASE
        if name.lower() == tech.lower() and name != tech and tech[:1].isupper():
            continue
        if re.search(rf"(?<![\w@]){re.escape(name)}(?:s|es)?(?!\w)", text, flags):
            return True
    return False


def add_technologies(files, model_name, system_prompt, schema, lookup, min_chars, dry_run):
    """Re-read long articles in full through the batch API and add any
    technologies not tagged yet. Existing tags and other fields are kept."""
    from extract_articles import extract_batched

    jobs = [(f, i, a) for f in files for i, a in enumerate(json.loads(f.read_text())["articles"])
            if len(a.get("full_text", "")) > min_chars]
    print(f"{len(jobs)} article(s) longer than {min_chars} characters")
    if dry_run or not jobs:
        return
    results = extract_batched([build_prompt(a) for _, _, a in jobs], model_name, system_prompt, schema)
    data = {f: json.loads(f.read_text()) for f, _, _ in jobs}
    added = errors = 0
    rejected = {}
    for (f, i, a), result in zip(jobs, results):
        if isinstance(result, Exception):
            print(f"  ERROR {f.stem} [{i}]: {result}")
            errors += 1
            continue
        tags = data[f]["articles"][i].setdefault("technologies", [])
        have = {t.lower() for t in tags}
        for tech in result.get("technologies", []):
            tech = normalize_technology(tech, lookup)
            if not tech or tech.lower() in have:
                continue
            if not is_named(tech, a["full_text"], lookup):
                rejected[tech] = rejected.get(tech, 0) + 1
                continue
            have.add(tech.lower())
            tags.append(tech)
            added += 1
    for f, d in data.items():
        f.write_text(json.dumps(d, indent=2) + "\n")
    print(f"Added {added} tag(s); {errors} error(s)")
    print("Rejected, name not found in the text: "
          + ", ".join(f"{t} ({n})" for t, n in sorted(rejected.items(), key=lambda x: -x[1])))


def main():
    parser = argparse.ArgumentParser(description="Enrich articles with affiliation/topics/technologies")
    parser.add_argument("--force", action="store_true", help="Re-run for every article")
    parser.add_argument("--issue", nargs="+", metavar="STEM", help="Only these issues, e.g. 2001_07 2002_05")
    parser.add_argument("--dry-run", action="store_true", help="Preview articles needing enrichment")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"LLM model to use (default: {DEFAULT_MODEL})")
    parser.add_argument("--add-technologies", action="store_true",
                        help="Re-read long articles in full and add technologies missing from their tags")
    parser.add_argument("--min-chars", type=int, default=4000,
                        help="With --add-technologies: only articles longer than this (default: 4000)")
    args = parser.parse_args()

    taxonomy = load_taxonomy()
    technologies_vocab = load_technologies()
    lookup = build_lookup(load_aliases(), technologies_vocab)
    system_prompt = build_system_prompt(taxonomy, technologies_vocab)
    schema = build_schema(taxonomy)

    files = [ISSUES_DIR / f"{stem}.json" for stem in args.issue] if args.issue else sorted(ISSUES_DIR.glob("*.json"))
    files = [f for f in files if f.stem != "cleaned_stories" and f.exists()]

    if args.add_technologies:
        model_name = "claude-haiku-4-5" if args.model == DEFAULT_MODEL else args.model
        add_technologies(files, model_name, system_prompt, schema, lookup, args.min_chars, args.dry_run)
        return

    to_process = []
    total = 0
    for f in files:
        data = json.loads(f.read_text())
        for i, article in enumerate(data.get("articles", [])):
            total += 1
            if args.force or needs_metadata(article):
                to_process.append((f, i, article))

    print(f"Total articles: {total}, needing enrichment: {len(to_process)}")

    if args.dry_run:
        for f, i, a in to_process:
            print(f"  {f.name} [{i}] {a.get('headline', '')[:60]}")
        return

    if not to_process:
        print("Nothing to do.")
        return

    model = llm.get_model(args.model)

    by_file = {}
    for f, i, a in to_process:
        by_file.setdefault(f, []).append((i, a))

    processed = 0
    errors = 0

    for filepath, articles in sorted(by_file.items()):
        data = json.loads(filepath.read_text())
        modified = False

        for idx, article in articles:
            processed += 1
            label = article.get("headline", "")[:50]
            print(f"[{processed}/{len(to_process)}] {filepath.name}[{idx}] {label}...", end=" ", flush=True)
            try:
                result = enrich_article(model, schema, system_prompt, article, lookup)
            except Exception as e:
                print(f"ERROR: {e}")
                errors += 1
                continue

            a = data["articles"][idx]
            a["affiliation"] = result.get("affiliation") or a.get("affiliation", "")
            # Only overwrite author_title if the old value looks like it was
            # actually an affiliation (the pre-v2 schema conflated the two).
            old_title = a.get("author_title", "")
            if result.get("author_title"):
                a["author_title"] = result["author_title"]
            elif old_title and old_title.strip().lower() == a["affiliation"].strip().lower():
                a["author_title"] = ""
            a["topics"] = result.get("topics", [])
            a["technologies"] = result.get("technologies", [])
            modified = True
            print("OK")

            if processed < len(to_process):
                time.sleep(0.3)

        if modified:
            filepath.write_text(json.dumps(data, indent=2) + "\n")
            print(f"  -> Updated {filepath.name}")

    print(f"\nDone. Processed {processed} articles ({errors} errors).")


if __name__ == "__main__":
    main()
