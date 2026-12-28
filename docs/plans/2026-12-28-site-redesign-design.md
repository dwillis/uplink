# Uplink site redesign: trends, trackers and indexes

## Context

The published site (dwillis.github.io/uplink, redirecting to thescoop.org/uplink) is a flat archive. What a visitor gets today:

- **Home** is one 1.6 MB page listing all 1,922 articles.
- **Topics** is a list of 12 names with counts; each topic page is another flat list (Technology: 652 cards, no year headings).
- **Technologies** (708 tags, the corpus's best trend signal) have no pages at all, and neither do **authors** (585 distinct bylines).
- **Search** downloads a 30 MB Lunr index.
- There is no chart anywhere, so the thing the corpus is for (how computer-assisted reporting changed from 1990 to 2007) is invisible.

Goal: a site where people can (1) see topics grow and change over time, (2) follow a specific technology or idea across the years, and (3) browse indexes of authors, topics and technologies.

Decisions made with Derek:

- An "idea" is **any word or phrase**: a term tracker over full text, with a few curated starter ideas.
- Authors: **split joint bylines and merge name variants** at build time via a checked-in alias file. `issues/*.json` is not touched.
- Stack: **extend the current Node build** in `docs/`. No framework, same GitHub Actions deploy, existing article URLs and JSON exports unchanged.

## Site map

| URL | Page | Status |
|---|---|---|
| `/` | Overview: the archive at a glance, trend highlights, ways in | replaces the flat list |
| `/issues/`, `/issues/{file}.html` | Year-by-year issue grid; a table of contents per issue (e.g. `1996_08`) | new |
| `/topics/`, `/topics/{slug}.html` | 12 topics with timelines | rebuilt, URLs kept |
| `/technologies/`, `/technologies/{slug}.html` | Technology index and timelines | new |
| `/authors/`, `/authors/{slug}.html` | Author index and pages | new |
| `/explore.html` | Term tracker and full-text search | new; `search.html` redirects here |
| `/article/{slug}.html` and `.json` | Article | URLs kept, more links added |
| `/data.html`, `/data/uplink-articles.json` | Data exports | kept |

Nav: Overview · Issues · Topics · Technologies · Authors · Explore · Data.

## Page designs

**Overview.** Short statement of what Uplink was; a chart of articles and issues per year; small multiples of the 12 topics' share over time; three or four "arcs" drawn from technology tags (storage: 9-track tape → CD-ROM → Web; databases: dBase/Paradox/FoxPro → Access → SQL Server/MySQL; mapping: Atlas GIS → ArcView → ArcGIS); links into each index and a few starter ideas for the tracker.

**Topic page.** Timeline of the topic's share of each year's articles; technologies and authors most associated with it; articles grouped under year headings with a year jump bar.

**Technology index.** Two views of the same list: A–Z, and by era (sorted by first appearance, showing first year, peak year, last year and a sparkline). Technologies with 3+ articles (about 150) get their own page; the long tail (502 appear once) is listed compactly, linking straight to the article.

**Technology page.** Timeline; first / peak / last year; technologies most often mentioned alongside it; authors who wrote about it most; articles grouped by year.

**Author index and page.** A–Z with article counts and active years. Author page: articles in date order, affiliations over time, the topics and technologies they wrote about. The 701 unsigned items are excluded from the index and counted in a note.

**Explore (term tracker + search).** Type one to four words or phrases, comma-separated. A line chart shows the share of each year's articles containing each term; below it, matching articles grouped by year with the phrase in context. State lives in the query string (`explore.html?q=foia,scraping`) so charts are linkable. A single term with no chart interest still works as plain search.

**Article page.** Byline links to author pages, technology badges link to technology pages, issue link, previous/next within the issue. Similar-articles block stays.

## Chart rules

- Default measure is **share of that year's articles**, not raw count, because volume swings from 14 articles (1990) to 237 (1996). Toggle to raw counts.
- 1990 and 2007 are partial years (3 and 2 issues); mark them as such on every timeline.
- A standing note explains that items stored both standalone and inside a column are counted twice (corpus invariant: do not dedupe).
- Charts on static pages are inline SVG generated at build time, so they work without JavaScript; JS adds hover values only.

## Implementation

All work is in `docs/` plus one new file in `data/`.

**New build modules (`docs/src/`)**

- `slugs.mjs`: single home for `topicSlug`, `techSlug`, `authorSlug`. Topic slug logic is currently duplicated in `render.mjs` and `templates/layout.mjs` (`topicBadges`); move it here unchanged so topic URLs stay the same. `techSlug` must disambiguate collisions (`OS/2`, `Lotus 1-2-3`, `modem/BBS`).
- `authors.mjs`: parse `author_name` into people (split on " and ", commas, "&"; leave `Jr.` style suffixes intact), then apply `data/author_aliases.json` (`{"Andrew Lehren": "Andy Lehren"}`). Adds `authors: [{name, slug}]` to each consolidated article; `author_name` stays as printed.
- `author-candidates.mjs`: one-off helper that prints likely variant pairs (same surname, compatible first name or initial) to draft the alias file for Derek's review.
- `aggregate.mjs`: one pass over consolidated articles producing per-year totals, topic × year, technology × year, author records, issue records, co-occurrence (technology ↔ technology, topic ↔ technology, author ↔ technology), and first/peak/last year per technology.
- `explore-data.mjs`: writes `build/data/text/{year}.json` (slug, headline, byline, month and full text per article) for the tracker. About 7 MB in total across 18 files, fetched in parallel and gzipped by Pages, versus the 30 MB index it replaces.

**Shared chart code**

- `docs/static/js/charts.js`: dependency-free ES module returning SVG strings (line chart, small multiple, sparkline, bar). Imported by the Node build for static pages and by the browser for the tracker, so there is one chart implementation.

**Templates (`docs/src/templates/`)**

- New: `home.mjs`, `issue-list.mjs`, `issue-detail.mjs`, `tech-list.mjs`, `tech-detail.mjs`, `author-list.mjs`, `author-detail.mjs`, `explore-page.mjs`, and a shared `article-group.mjs` (articles under year headings; replaces the `articleCard` copy in `topic-detail.mjs`).
- Changed: `layout.mjs` (nav, drop the Lunr CDN script), `topic-list.mjs`, `topic-detail.mjs`, `article-detail.mjs`, `data-page.mjs` (document the new pages; fix the hard-coded "145 issues").
- Removed: `article-list.mjs`, `search-page.mjs` (replaced by a redirect stub at `search.html`).

**Changed build files**

- `build.mjs`: add author parsing and aggregation steps; replace the search-index step with `explore-data`; pass aggregates to `render`.
- `render.mjs`: write the new page sets; build an id → article map instead of `articles.find` per lookup.
- `consolidate.mjs`: carry the issue file name through so issue pages have stable URLs. Reuse `makeSlug` and the technology normalization as they are.
- Delete `search-index.mjs`, `static/js/search.js`; drop `lunr` from `package.json`. `natural` stays for `similarity.mjs`.
- `static/js/explore.js`: tracker and search logic. `static/css/style.css`: rewritten for the new layout (responsive, light and dark).

**Kept as is**: `exports.mjs`, `data/uplink-articles.json`, per-article JSON, `data/articles.json`, `mint-ids.mjs`, `topics.mjs`, `.github/workflows/build.yml`.

**Not included**: published trend datasets (technologies-by-year and similar), which Derek declined earlier; the aggregates here feed charts only. Grouping technologies into families (databases, GIS, online services) needs curation and is left as a follow-up.

## Order of work

1. Save this design to `docs/plans/2026-12-28-site-redesign-design.md` (repo convention).
2. Foundation: `slugs.mjs`, `authors.mjs` + draft `data/author_aliases.json` (Derek reviews), `aggregate.mjs`, `charts.js`, new layout and CSS.
3. Indexes: issues, authors, technologies, topics.
4. Trends: overview page, topic and technology timelines.
5. Explore: text shards, tracker, search redirect; remove Lunr.
6. Article-page links, data page, README and CLAUDE.md site sections.

Each step leaves a building, deployable site.

## Verification

- `cd docs && npm run build` completes; article count is still 1,922 and every article is linked from exactly one issue page.
- A small check script walks `docs/build/**/*.html` and confirms every internal `href` resolves to a file, and that every pre-existing `article/*.html`, `article/*.json` and `topics/*.html` path still exists (compare against the current build's file list before starting).
- Aggregates cross-checked against an independent Python count over `issues/*.json` for a few known values: World Wide Web 439 articles, Excel 355, David Herzog 36 before aliasing, per-year totals (1996 = 237).
- Tracker spot checks against a Python regex count per year for "9-track", "world wide web" and a two-word phrase.
- No HTML page over about 300 KB; total `build/data/` smaller than today's 41 MB.
- `npm run dev`, then view in the browser pane at desktop and mobile widths, light and dark: overview, one topic, one technology, one author, one issue, explore with a shared `?q=` link, and one article with JavaScript disabled for the static charts.
- `uv run python src/report.py --check` still passes (nothing in `issues/` changed).
