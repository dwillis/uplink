#!/usr/bin/env python3
"""
Export the corpus as Instiki wiki source pages (see README, "Wiki").

Reads the published JSON export (docs/build/data/uplink-articles.json -- run
`cd docs && npm run build` first) and writes <out>/ (default: wiki/):

    pages/<type>/<key>.md   one generated page per file, for eyeballing/diffs
    manifest.json           ordered {name, type, key, content} entries -- the
                            importer's input (tools/instiki_import.rb)

Every tool/topic/person/organization/issue mention becomes a [[wiki link]], so
Instiki's reference tracker gives each entity page an automatic "who links
here" listing; years and page types are Instiki categories. Page names are
deterministic (same corpus -> same names), and hand-edited pages are never
clobbered: the importer only revises pages it wrote itself.

Entity handling (see data/wiki_entities.json):
  - `author_name` can hold several people ("A and B"); it is split on
    " and " / " & " plus manual "splits", then deduped case-insensitively
    (the most-cased variant wins).
  - `affiliation` is NOT auto-split -- "The News and Observer" is one paper --
    so composites (e.g. "IRE and NICAR") go in manual "splits" instead.
  - Off-vocabulary `technologies` strings pass through verbatim; merge their
    pages later inside the wiki if warranted.
"""

import argparse
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

from slugify import slugify

from pipeline_common import DATA_DIR, REPO_ROOT

EXPORT_JSON = REPO_ROOT / "docs" / "build" / "data" / "uplink-articles.json"
ENTITIES_PATH = DATA_DIR / "wiki_entities.json"

# ":" collides with cross-web [[Web:Page]] links, "|" with [[Page|text]],
# "["/"]" with links themselves, "#" with [[Page#anchor]] fragments.
UNSAFE_NAME_RE = re.compile(r"[:|\[\]#]")
MAX_NAME_LEN = 200  # Instiki caps page names at 242 minus the web address; leave suffix headroom
PERSON_SPLIT_RE = re.compile(r"\s+(?:and|&)\s+", re.IGNORECASE)
BY_PREFIX_RE = re.compile(r"^\s*[Bb]y\s+")
PHANTOM_CATEGORY_RE = re.compile(r"^category: ", re.MULTILINE)

CATEGORY_FOR_TYPE = {
    "topic": "topics",
    "tool": "tools",
    "person": "people",
    "organization": "organizations",
    "article": "articles",
    "issue": "issues",
    "home": "",
}

ENTITY_BLURBS = {
    "topic": "Articles on this topic appear below via the reference tracker.",
    "tool": "A technology mentioned in the Uplink archive; articles mentioning it appear below via the reference tracker.",
    "person": "A journalist whose bylines appear in the Uplink archive; their articles appear below via the reference tracker.",
    "organization": "An organization appearing in the byline affiliations of the Uplink archive; its articles appear below via the reference tracker.",
}


def load_export(path):
    corpus = json.loads(Path(path).read_text())
    articles = corpus.get("articles", [])
    if corpus.get("count") != len(articles):
        print(f"warning: export claims {corpus.get('count')} articles, found {len(articles)}", file=sys.stderr)
    if not articles:
        sys.exit("no articles in export -- run `cd docs && npm run build` first")
    return articles


def load_entity_overrides():
    if not ENTITIES_PATH.exists():
        return {"people": {"splits": {}, "aliases": {}}, "organizations": {"splits": {}, "aliases": {}}}
    data = json.loads(ENTITIES_PATH.read_text())
    for kind in ("people", "organizations"):
        data.setdefault(kind, {})
        data[kind].setdefault("splits", {})
        data[kind].setdefault("aliases", {})
    return data


def page_name(raw):
    """A name Instiki wiki links can carry verbatim (sanitized, capped)."""
    name = UNSAFE_NAME_RE.sub(" ", str(raw))
    return re.sub(r"\s+", " ", name).strip()[:MAX_NAME_LEN].strip() or "Untitled"


def canonical_value(variants):
    """The most-cased variant wins a case-insensitive dedupe."""
    return max(variants, key=lambda s: (sum(1 for c in s if c.isupper()), s))


def canonical_index(strings):
    """lowercase key -> canonical name, in first-seen order."""
    order, variants = [], {}
    for s in strings:
        stripped = s.strip()
        if not stripped:
            continue
        key = stripped.lower()
        if key not in variants:
            variants[key] = []
            order.append(key)
        variants[key].append(stripped)
    return {key: canonical_value(variants[key]) for key in order}


def split_people(author_name, overrides):
    """Split a byline string into individual people (order preserved)."""
    name = BY_PREFIX_RE.sub("", author_name).strip()
    if name in overrides["splits"]:
        return list(overrides["splits"][name])
    return [p.strip() for p in PERSON_SPLIT_RE.split(name) if p.strip()]


def split_orgs(affiliation, overrides):
    """Affiliations are never auto-split (newspaper names contain "and")."""
    name = affiliation.strip()
    if name in overrides["splits"]:
        return list(overrides["splits"][name])
    return [name] if name else []


def apply_aliases(names, aliases):
    return [aliases.get(n.lower(), n) for n in names]


def wiki_link(name):
    return f"[[{name}]]"


def link_list(names):
    """A, B and C -- natural byline-style list of wiki links."""
    if not names:
        return ""
    if len(names) == 1:
        return wiki_link(names[0])
    return ", ".join(wiki_link(n) for n in names[:-1]) + " and " + wiki_link(names[-1])


class NameRegistry:
    """Claims unique Instiki page names. Entities demand their exact name
    (generated links target it); articles fall back to dated suffixes."""

    def __init__(self):
        self._used = set()

    def claim(self, name):
        if name.lower() in self._used:
            raise SystemExit(
                f"page-name collision between entities: {name!r} -- "
                "resolve it via data/wiki_entities.json (splits/aliases)"
            )
        self._used.add(name.lower())
        return name

    def claim_dated(self, name, article):
        """For article pages: headline -> (Year) -> (Month Year) -> id."""
        candidates = [name]
        year, month = article.get("year"), article.get("month", "")
        if year:
            candidates.append(f"{name} ({year})")
            if month:
                candidates.append(f"{name} ({month} {year})")
        candidates.append(str(article["id"]))
        for candidate in candidates:
            if candidate.lower() not in self._used:
                self._used.add(candidate.lower())
                return candidate
        raise SystemExit(f"could not find a free page name for article {article['id']}")


def article_content(article, issue_page, people, tool_pages, topic_pages):
    """The Instiki Markdown body of one article page."""
    org_page = article["_org_page"]
    lines = [f"<!-- uplink_id: {article['id']} -->", ""]
    headline = article.get("headline", "").strip() or article["id"]
    lines += [f"# {headline}", ""]
    if article.get("kicker", "").strip():
        lines += [f"*{article['kicker'].strip()}*", ""]
    lines += [f"From {wiki_link(issue_page)}.", ""]
    if people:
        by = "By " + link_list(people)
        if len(people) == 1 and org_page:
            by += " of " + wiki_link(org_page)
        lines += [by, ""]
        if len(people) == 1 and article.get("author_title", "").strip():
            lines += [f"_{article['author_title'].strip()}_", ""]
    if article.get("summary", "").strip():
        lines += ["> " + article["summary"].strip().replace("\n", "\n> "), ""]
    if topic_pages:
        lines += [f"Topics: {join_links(topic_pages)}", ""]
    if tool_pages:
        lines += [f"Tools: {join_links(tool_pages)}", ""]
    lines += ["## Full text", "", article.get("full_text", "").strip(), ""]
    lines += ["category: articles" + (f", {article['year']}" if article.get("year") else "")]
    return "\n".join(lines).strip() + "\n"


def join_links(names):
    return ", ".join(wiki_link(n) for n in names)


def issue_content(issue, article_names):
    n = len(article_names)
    lines = [
        f"# Uplink, {issue['month']} {issue['year']}",
        "",
        f"{n} article{'s' if n != 1 else ''} in this issue.",
        "",
    ]
    lines += [f"- {wiki_link(name)}" for name in article_names]
    lines += ["", f"category: issues, {issue['year']}"]
    return "\n".join(lines).strip() + "\n"


def person_content(name, key, articles_by_person, orgs, org_page):
    """Person stub plus titles/affiliations seen in single-author articles."""
    titles, seen_orgs = [], []
    for a in articles_by_person.get(key, []):
        if len(a["_people"]) != 1:
            continue
        title = a.get("author_title", "").strip()
        if title and title not in titles:
            titles.append(title)
        for org_key in {o.lower() for o in a["_orgs"]}:
            if org_key in orgs and orgs[org_key] not in seen_orgs:
                seen_orgs.append(orgs[org_key])
    lines = [f"# {name}", "", ENTITY_BLURBS["person"]]
    if titles:
        lines += ["", "Titles seen: " + "; ".join(titles)]
    if seen_orgs:
        lines += ["", "Affiliations seen: " + join_links(seen_orgs)]
    lines += ["", "category: people"]
    return "\n".join(lines).strip() + "\n"


def entity_stub_content(entity_type, name):
    category = CATEGORY_FOR_TYPE[entity_type]
    return "\n".join([f"# {name}", "", ENTITY_BLURBS[entity_type], "", f"category: {category}"]).strip() + "\n"


def homepage_content(topics, articles_count, issues, issue_page_names):
    lines = [
        "# Uplink Archive",
        "",
        f"A wiki over the Uplink newsletter archive (October 1990 - March 2007): "
        f"{len(issues)} issues and {articles_count} articles, linking the journalists, "
        "news organizations, tools, and topics of computer-assisted reporting.",
        "",
        "Every article page links to the people, organizations, tools, and topics it "
        "mentions; each of those pages lists its articles back via the reference "
        "tracker. Follow any page's category line to browse -- articles and issues "
        "by year, plus people, organizations, topics, and tools. This page is yours to edit.",
        "",
        "## Topics",
        "",
    ]
    lines += [f"- {wiki_link(t)}" for t in topics]
    lines += ["", "## Issues", ""]
    for year in sorted({i["year"] for i in issues}):
        year_issues = [i for i in issues if i["year"] == year]
        lines += [f"### {year}", ""]
        lines += [f"- {wiki_link(issue_page_names[i['key']])}" for i in year_issues]
        lines += [""]
    return "\n".join(lines).strip() + "\n"


def build_pages(articles, overrides):
    """Returns an ordered list of {name, type, key, content} manifest entries."""
    taxonomy = list(json.loads((DATA_DIR / "taxonomy.json").read_text()))
    registry = NameRegistry()

    # -- entity resolution -------------------------------------------------
    for a in articles:
        a["_people"] = apply_aliases(split_people(a.get("author_name", ""), overrides["people"]), overrides["people"]["aliases"])
        a["_orgs"] = apply_aliases(split_orgs(a.get("affiliation", ""), overrides["organizations"]), overrides["organizations"]["aliases"])

    topics = [t for t in taxonomy if any(t in a.get("topics", []) for a in articles)]
    tools = canonical_index(t for a in articles for t in a.get("technologies", []))
    people = canonical_index(p for a in articles for p in a["_people"])
    orgs = canonical_index(o for a in articles for o in a["_orgs"])

    # Resolve every page name before emitting content, so links are stable.
    topic_page = {t: registry.claim(page_name(t)) for t in topics}
    tool_page = {key: registry.claim(page_name(name)) for key, name in tools.items()}
    person_page = {key: registry.claim(page_name(name)) for key, name in people.items()}
    org_page = {key: registry.claim(page_name(name)) for key, name in orgs.items()}

    for a in articles:
        a["_org_page"] = org_page[a["_orgs"][0].lower()] if a["_orgs"] else None

    # -- issues (grouped by year + month string, corpus order preserved) --
    issue_keys, issue_articles = [], {}
    for a in articles:
        key = f"{a['year']}|{a['month']}"
        if key not in issue_articles:
            issue_keys.append(key)
            issue_articles[key] = []
        issue_articles[key].append(a)
    issue_keys.sort(key=lambda k: (int(k.split("|")[0]), issue_articles[k][0].get("monthNum", 0)))
    issue_page_name = {key: registry.claim(page_name(key.replace("|", " "))) for key in issue_keys}

    # -- article pages -----------------------------------------------------
    suffixed_ids = []
    for a in articles:
        base = page_name(a.get("headline", "").strip() or a["id"])
        a["_page"] = registry.claim_dated(base, a)
        if a["_page"] != base:
            suffixed_ids.append(a["id"])

    # -- emit ---------------------------------------------------------------
    pages = []

    def emit(name, page_type, key, content):
        pages.append({"name": name, "type": page_type, "key": key, "content": content})

    for t in topics:
        emit(topic_page[t], "topic", slugify(t), entity_stub_content("topic", topic_page[t]))
    for key in sorted(tools):
        emit(tool_page[key], "tool", slugify(tools[key]), entity_stub_content("tool", tool_page[key]))
    articles_by_person = {}
    for a in articles:
        for key in {p.lower() for p in a["_people"]}:
            articles_by_person.setdefault(key, []).append(a)
    for key in sorted(people):
        emit(person_page[key], "person", slugify(people[key]),
             person_content(people[key], key, articles_by_person, orgs, org_page))
    for key in sorted(orgs):
        emit(org_page[key], "organization", slugify(orgs[key]), entity_stub_content("organization", org_page[key]))
    for key in issue_keys:
        year, month = key.split("|")
        articles_in_issue = issue_articles[key]
        emit(issue_page_name[key], "issue", slugify(f"{year}-{month}"),
             issue_content({"year": year, "month": month}, [a["_page"] for a in articles_in_issue]))
    for a in articles:
        tool_pages = [tool_page[k] for k in canonical_index(a.get("technologies", []))]
        topic_pages = [topic_page[t] for t in a.get("topics", []) if t in topic_page]
        issue_key = f"{a['year']}|{a['month']}"
        emit(a["_page"], "article", a["id"],
             article_content(a, issue_page_name[issue_key], [person_page[p.lower()] for p in a["_people"]], tool_pages, topic_pages))

    issues = [{"key": key, "year": int(key.split("|")[0])} for key in issue_keys]
    pages.append({
        "name": "HomePage",
        "type": "home",
        "key": "homepage",
        "content": homepage_content([topic_page[t] for t in topics], len(articles), issues, issue_page_name),
    })

    phantom_ids = [a["id"] for a in articles
                   if "[[" in a.get("full_text", "") or PHANTOM_CATEGORY_RE.search(a.get("full_text", ""))]
    return pages, {"suffixed": suffixed_ids, "phantom": phantom_ids}


def main():
    parser = argparse.ArgumentParser(description="Export the corpus as Instiki wiki source pages")
    parser.add_argument("--export", default=str(EXPORT_JSON),
                        help="path to uplink-articles.json (default: docs build output)")
    parser.add_argument("--out", default=str(REPO_ROOT / "wiki"),
                        help="output directory (default: ./wiki)")
    args = parser.parse_args()

    articles = load_export(args.export)
    overrides = load_entity_overrides()
    pages, stats = build_pages(articles, overrides)

    out_dir = Path(args.out)
    pages_dir = out_dir / "pages"
    shutil.rmtree(pages_dir, ignore_errors=True)
    pages_dir.mkdir(parents=True, exist_ok=True)

    for p in pages:
        type_dir = pages_dir / CATEGORY_FOR_TYPE[p["type"]]
        type_dir.mkdir(parents=True, exist_ok=True)
        key = p["key"]  # distinct names can share a slug ("A.B. Smith" / "A.B Smith"); suffix to match
        candidate, n = key, 2
        while (type_dir / f"{candidate}.md").exists():
            candidate = f"{key}-{n}"
            n += 1
        (type_dir / f"{candidate}.md").write_text(p["content"], encoding="utf-8")
    (out_dir / "manifest.json").write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")

    counts = Counter(p["type"] for p in pages)
    print(f"Wrote {len(pages)} pages to {out_dir}/")
    for page_type in ("article", "issue", "topic", "tool", "person", "organization", "home"):
        print(f"  {page_type:15} {counts[page_type]}")
    print(f"manifest: {out_dir / 'manifest.json'}")
    print(f"article names disambiguated with a date suffix: {len(stats['suffixed'])}")
    if stats["phantom"]:
        print(f"watch: {len(stats['phantom'])} articles whose full text contains '[[' or a 'category:' line "
              f"(risk of accidental wiki links/categories), e.g. {stats['phantom'][:3]}")


if __name__ == "__main__":
    main()