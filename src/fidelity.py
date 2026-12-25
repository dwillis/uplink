"""
Score stored articles against their issue's OCR source.

The ending of an article says nothing about whether its middle is there: a
summary or an abridgement can be long enough and end in a full stop. These
checks compare the wording itself, using 5-word phrases:

- support:  share of the article's phrases that occur in the source. Low
            values mean paraphrase (or badly garbled OCR).
- omitted:  source words skipped between consecutive matched phrases and not
            claimed by any other article, relative to the article's length.
- jump_cut: the article stops at its own "continued on page N" line.
- shared:   share of the article's phrases that also belong to another
            article, used to reject a repair that swallows its neighbours.

Estimates, not proofs: interleaved columns and ads inflate `omitted`.
Pure stdlib, no LLM calls.
"""

import re
from collections import defaultdict

from pipeline_common import parse_text_pages

N = 5
MIN_WORDS = 40          # too short to score reliably below this
MIN_SUPPORT = 0.7
MAX_OMITTED = 0.3
GAP_MIN, GAP_MAX = 12, 1500  # ignore OCR noise; ignore jumps across the issue

# Only real tags: a bare "<" in body text must not swallow what follows it.
TAG_RE = re.compile(
    r"</?(?:div|img|table|thead|tbody|tr|td|th|p|br|span|html|body|center|b|i|sup|sub)\b[^<>]{0,300}>",
    re.IGNORECASE)
HYPHEN_RE = re.compile(r"(\w)[-\u00ad]\s+(?=[a-z])")
JUMP_RE = re.compile(r"^(?:\w+ ){0,12}continued on page")
NAME = r"([A-Z][a-z]+(?: [A-Z]\.)? [A-Z][A-Za-z'\u2019]+)"
BYLINE_RES = [
    re.compile(r"^\W{0,4}By " + NAME, re.MULTILINE),
    re.compile(NAME + r"(?:,[^.\n]{0,60})? can be (?:reached|contacted)"),
]


def tokens(text):
    text = HYPHEN_RE.sub(r"\1", TAG_RE.sub(" ", text))
    return re.findall(r"[a-z0-9]+", text.lower().replace("\u2019", "'").replace("'", ""))


def phrases(toks):
    return [tuple(toks[i:i + N]) for i in range(len(toks) - N + 1)]


class IssueSource:
    def __init__(self, stem):
        self.text = "\n\n".join(parse_text_pages(stem))
        self.tokens = tokens(self.text)
        self.positions = defaultdict(list)
        for i, p in enumerate(phrases(self.tokens)):
            self.positions[p].append(i)

    def covered(self, texts):
        """Source word positions claimed by any of `texts`."""
        out = set()
        for text in texts:
            for p in phrases(tokens(text)):
                for start in self.positions.get(p, ()):
                    out.update(range(start, start + N))
        return out

    def score(self, full_text, others=frozenset()):
        """Score one article; `others` is the covered() set of its neighbours."""
        toks = tokens(full_text)
        ph = phrases(toks)
        if len(toks) < MIN_WORDS:
            return {"words": len(toks), "support": None, "omitted": 0.0,
                    "jump_cut": False, "shared": 0.0, "gaps": []}
        hits = [p for p in ph if p in self.positions]
        unique = sorted({self.positions[p][0] for p in hits if len(self.positions[p]) == 1})
        own = self.covered([full_text])
        gaps, omitted = [], 0
        for a, b in zip(unique, unique[1:]):
            if GAP_MIN < b - a < GAP_MAX:
                skipped = [k for k in range(a + N, b) if k not in others and k not in own]
                omitted += len(skipped)
                if len(skipped) >= GAP_MIN:
                    gaps.append(" ".join(self.tokens[k] for k in skipped))
        tail = [self.positions[p][0] for p in phrases(toks[-MIN_WORDS:])
                if len(self.positions.get(p, ())) == 1]
        jump_cut = False
        if tail:
            end = max(tail) + N
            jump_cut = bool(JUMP_RE.match(" ".join(self.tokens[end:end + 25])))
        return {
            "words": len(toks),
            "support": len(hits) / len(ph),
            "omitted": omitted / len(toks),
            "jump_cut": jump_cut,
            "shared": sum(1 for p in unique if p in others) / len(unique) if unique else 0.0,
            "gaps": sorted(gaps, key=len, reverse=True),
        }

    def score_all(self, articles):
        """Score every article in an issue against the others' coverage."""
        covers = [self.covered([a.get("full_text", "")]) for a in articles]
        return [self.score(a.get("full_text", ""), merge_others(covers, i))
                for i, a in enumerate(articles)]


def merge_others(covers, i):
    return set().union(*(c for j, c in enumerate(covers) if j != i))


def problems(score):
    """Reasons an article can't be called a faithful transcription."""
    out = []
    if score["support"] is not None and score["support"] < MIN_SUPPORT:
        out.append(f"only {score['support']:.0%} of phrases found in source")
    if score["omitted"] > MAX_OMITTED:
        out.append(f"skips source text equal to {score['omitted']:.0%} of its length")
    if score["jump_cut"]:
        out.append("stops at a 'continued on page' line")
    return out


def repeated_text(articles, threshold=0.8):
    """Index pairs whose texts are essentially the same, each containing most
    of the other. A column stored next to its own items doesn't count."""
    sets = [set(phrases(tokens(a.get("full_text", "")))) for a in articles]
    return [(i, j) for i in range(len(sets)) for j in range(i + 1, len(sets))
            if sets[i] and sets[j]
            and len(sets[i] & sets[j]) >= threshold * max(len(sets[i]), len(sets[j]))]


def missing_bylines(source_text, credited):
    """Names signed in the source that no entry in `credited` (strings) carries."""
    known = "".join(tokens(" ".join(credited)))
    names = {n for r in BYLINE_RES for n in r.findall(source_text)}
    return sorted(n for n in names if "".join(tokens(n.split()[-1])) not in known)
