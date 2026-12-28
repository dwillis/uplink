import { topicSlug, techSlug, authorSlug, assignSlugs } from './slugs.mjs';
import { nameParts } from './authors.mjs';

// Technologies mentioned in fewer articles than this are listed on the
// index page but don't get a page of their own.
export const TECH_PAGE_MIN = 3;

export const ERAS = [
  { from: 1990, to: 1995 },
  { from: 1996, to: 2000 },
  { from: 2001, to: 2007 },
];

const NOT_A_TREND_TOPIC = 'Other';

function countByYear(articles, years) {
  const counts = new Map(years.map(y => [y, 0]));
  for (const a of articles) counts.set(a.year, counts.get(a.year) + 1);
  return years.map(y => counts.get(y));
}

// Case-only variants of a tag ("DIALOG", "Dialog") count as one technology.
const techKey = name => name.toLowerCase();

function tally(items) {
  const counts = new Map();
  for (const item of items) counts.set(item, (counts.get(item) || 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
}

// One pass over the consolidated articles; every page and chart reads from
// the object this returns.
export function aggregate(articles, topicNames) {
  const years = [...new Set(articles.map(a => a.year))].sort((a, b) => a - b);
  const totals = countByYear(articles, years);

  // Issues, in publication order; file names sort by date.
  const issueMap = new Map();
  for (const a of articles) {
    if (!issueMap.has(a.issue)) {
      issueMap.set(a.issue, { key: a.issue, year: a.year, month: a.month, articles: [] });
    }
    issueMap.get(a.issue).articles.push(a);
  }
  const issues = [...issueMap.values()].sort((a, b) => (a.key < b.key ? -1 : 1));
  for (const issue of issues) issue.articles.sort((a, b) => a.position - b.position);
  const issuesPerYear = years.map(y => issues.filter(i => i.year === y).length);

  // The first and last years weren't published (or archived) in full.
  const partial = [years[0], years[years.length - 1]];

  // Highest share of a year's articles, ignoring the partial years unless
  // there is nothing else.
  function peakYear(counts) {
    const best = idxs => idxs
      .filter(i => counts[i] > 0)
      .sort((a, b) => counts[b] / totals[b] - counts[a] / totals[a] || a - b)[0];
    const all = years.map((_, i) => i);
    const i = best(all.filter(i => !partial.includes(years[i]))) ?? best(all);
    return { year: years[i], share: counts[i] / totals[i] };
  }

  const span = list => ({ first: list[0].year, last: list[list.length - 1].year });

  // Topics
  const topics = topicNames.map(name => {
    const list = articles.filter(a => a.topics.includes(name));
    return { name, slug: topicSlug(name), articles: list, counts: countByYear(list, years), ...span(list) };
  }).sort((a, b) => b.articles.length - a.articles.length);
  for (const t of topics) t.peak = peakYear(t.counts);

  // Technologies
  const techMap = new Map();
  for (const a of articles) {
    for (const key of new Set(a.technologies.map(techKey))) {
      if (!techMap.has(key)) techMap.set(key, { key, spellings: [], articles: [] });
      const t = techMap.get(key);
      t.spellings.push(a.technologies.find(n => techKey(n) === key));
      t.articles.push(a);
    }
  }
  const technologies = [...techMap.values()].map(t => ({
    key: t.key,
    name: tally(t.spellings)[0][0],
    articles: t.articles,
    counts: countByYear(t.articles, years),
    hasPage: t.articles.length >= TECH_PAGE_MIN,
    ...span(t.articles),
  }));
  for (const t of technologies) t.peak = peakYear(t.counts);
  assignSlugs(technologies.filter(t => t.hasPage), techSlug);
  const techByKey = new Map(technologies.map(t => [t.key, t]));
  const findTech = name => techByKey.get(techKey(name));

  // Authors
  const authorMap = new Map();
  for (const a of articles) {
    for (const name of a.authors) {
      if (!authorMap.has(name)) authorMap.set(name, { name, ...nameParts(name), articles: [] });
      authorMap.get(name).articles.push(a);
    }
  }
  const authors = [...authorMap.values()];
  assignSlugs(authors, authorSlug);
  for (const p of authors) {
    Object.assign(p, span(p.articles));
    p.counts = countByYear(p.articles, years);
    p.affiliations = affiliations(p);
  }
  authors.sort((a, b) =>
    a.surname.localeCompare(b.surname, 'en', { sensitivity: 'base' }) || a.given.localeCompare(b.given));

  // Most common companions of a set of articles, as [item, count] pairs.
  const topTech = (list, n, except) =>
    tally(list.flatMap(a => [...new Set(a.technologies.map(findTech))]).map(t => t.key))
      .filter(([key]) => key !== except)
      .slice(0, n)
      .map(([key, count]) => [techByKey.get(key), count]);
  const topAuthors = (list, n) =>
    tally(list.flatMap(a => a.authors)).slice(0, n).map(([name, count]) => [authorMap.get(name), count]);
  const topTopics = (list, n) => {
    const byName = new Map(topics.map(t => [t.name, t]));
    return tally(list.flatMap(a => a.topics)).slice(0, n).map(([name, count]) => [byName.get(name), count]);
  };

  return {
    articles, years, totals, partial, issues, issuesPerYear,
    topics, trendTopics: topics.filter(t => t.name !== NOT_A_TREND_TOPIC),
    technologies, findTech, authors, findAuthor: name => authorMap.get(name),
    topTech, topAuthors, topTopics,
    unsigned: articles.filter(a => a.authors.length === 0).length,
    bySlug: new Map(articles.map(a => [a.slug, a])),
  };
}

// Where someone worked over time, from solo bylines only: on a joint byline
// the affiliation field covers everyone.
function affiliations(author) {
  const out = new Map();
  for (const a of author.articles) {
    if (a.authors.length !== 1 || !a.affiliation) continue;
    const key = a.affiliation.toLowerCase().replace(/^the /, '');
    if (!out.has(key)) out.set(key, { name: a.affiliation, first: a.year, last: a.year });
    out.get(key).last = a.year;
  }
  return [...out.values()];
}
