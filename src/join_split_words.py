#!/usr/bin/env python3
"""
Rejoin words that were hyphenated at a line end in print and stored with the
break still in them ("jour- nalists" -> "journalists") in issues/*.json.

Each break is settled by how the rest of the corpus writes the word:
  join     "da- tabases"         -> "databases"
  hyphen   "computer- assisted"  -> "computer-assisted"
  keep     "small- to medium-sized", a real suspended hyphen
Breaks the vocabulary can't settle are listed for a person to decide; put the
decision in data/split_word_overrides.json (the break as stored -> the right
text, or the break itself to leave it alone, as with a dash that lost a space).

Usage:
    uv run python src/join_split_words.py            # show what would change
    uv run python src/join_split_words.py --apply    # rewrite issues/*.json
    uv run python src/join_split_words.py --check    # exit 1 if any remain
"""

import argparse
import json
import re
import sys
from collections import Counter

from pipeline_common import DATA_DIR, ISSUES_DIR

OVERRIDES_PATH = DATA_DIR / "split_word_overrides.json"
DICTIONARY_PATH = "/usr/share/dict/words"  # optional second opinion

# A break: letters, a hyphen, white space, letters. Not part of a URL, a
# number or a longer hyphenated chain on the left.
BREAK_RE = re.compile(r"(?<![\w@/.\-])([A-Za-z]+(?:-[A-Za-z]+)*)-\s+([A-Za-z]+)(?![A-Za-z])")
WORD_RE = re.compile(r"(?<![\w-])[a-z]+(?:-[a-z]+)*(?![\w-])")
SUSPENDED = {"and", "or", "to", "nor", "through", "versus", "vs", "but"}


def issue_files():
    return [p for p in sorted(ISSUES_DIR.glob("*.json")) if p.stem != "cleaned_stories"]


def load_vocabulary(texts):
    """Counts of every word and hyphenated compound outside the breaks."""
    vocab = Counter()
    for text in texts:
        vocab.update(WORD_RE.findall(BREAK_RE.sub(" ", text).lower()))
    return vocab


def load_dictionary():
    try:
        with open(DICTIONARY_PATH) as f:
            return {w.strip().lower() for w in f}
    except OSError:
        return set()


def in_dictionary(word, dictionary):
    if word in dictionary:
        return True
    for suffix, stems in (("s", ("",)), ("es", ("",)), ("ies", ("y",)), ("ed", ("", "e")),
                          ("ied", ("y",)), ("ing", ("", "e")), ("ers", ("", "e")), ("er", ("", "e"))):
        if word.endswith(suffix) and any(word[:-len(suffix)] + s in dictionary for s in stems):
            return True
    return False


def decide(left, right, vocab, dictionary, overrides):
    """Return (kind, text) where kind is join, hyphen, keep or unsure."""
    broken = f"{left}- {right}"
    if broken in overrides:
        return ("keep" if overrides[broken] == broken else "override"), overrides[broken]

    # Only the last part of a chain was broken: "computer-as- sisted".
    head, _, tail = left.rpartition("-")
    joined = (tail + right).lower()
    n_joined = vocab[joined] + (vocab[f"{head}-{joined}".lower()] if head else 0)
    n_hyphen = vocab[f"{left}-{right}".lower()]
    if right.lower() in SUSPENDED and not n_joined:
        return "keep", broken
    if n_joined > n_hyphen:
        return "join", left + right
    if n_hyphen:
        return "hyphen", f"{left}-{right}"
    if in_dictionary(joined, dictionary):
        return "join", left + right
    return "unsure", broken


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="rewrite issues/*.json")
    mode.add_argument("--check", action="store_true", help="exit 1 if any break could be fixed or is undecided")
    args = parser.parse_args()

    issues = {p: json.loads(p.read_text()) for p in issue_files()}
    vocab = load_vocabulary(a.get("full_text") or "" for d in issues.values() for a in d.get("articles", []))
    dictionary = load_dictionary()
    overrides = json.loads(OVERRIDES_PATH.read_text()) if OVERRIDES_PATH.exists() else {}

    found = {}
    counts = Counter()
    touched = 0

    def fix(match):
        kind, text = decide(match[1], match[2], vocab, dictionary, overrides)
        counts[kind] += 1
        broken = re.sub(r"\s+", " ", match[0])
        context = re.sub(r"\s+", " ", match.string[max(0, match.start() - 40):match.end() + 30])
        found.setdefault(kind, {}).setdefault((broken, text), []).append(context)
        return match[0] if kind in ("keep", "unsure") else text

    for path, data in issues.items():
        changed = False
        for article in data.get("articles", []):
            text = article.get("full_text") or ""
            # Repeat for words broken twice: "com- puter- assisted".
            fixed = BREAK_RE.sub(fix, text)
            while fixed != text:
                article["full_text"], changed = fixed, True
                text, fixed = fixed, BREAK_RE.sub(fix, fixed)
        touched += changed
        if changed and args.apply:
            path.write_text(json.dumps(data, indent=2, ensure_ascii=True) + "\n")

    if not args.check:
        for kind in ("join", "override", "hyphen", "keep", "unsure"):
            print(f"\n== {kind} ==")
            for (broken, text), contexts in sorted(found.get(kind, {}).items()):
                shown = f"  [{contexts[0]}]" if kind in ("keep", "unsure") else ""
                print(f"{len(contexts):4d}  {broken}" + (f" -> {text}" if text != broken else "") + shown)
    print(f"\n{dict(counts)} in {touched} issues" + ("" if args.apply else " (nothing written)"))

    if args.check:
        sys.exit(1 if touched or counts["unsure"] else 0)


if __name__ == "__main__":
    main()
