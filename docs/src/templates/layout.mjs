import { esc } from '../../static/js/charts.js';
import { topicSlug } from '../slugs.mjs';

export const BASE_PATH = '/uplink';

export const escapeHtml = esc;

const NAV = [
  ['', 'Overview'],
  ['issues/', 'Issues'],
  ['topics/', 'Topics'],
  ['technologies/', 'Technologies'],
  ['authors/', 'Authors'],
  ['explore.html', 'Explore'],
  ['data.html', 'Data'],
];

// `section` is the nav entry to mark as current; `scripts` are ES modules in
// static/js/.
export function layout({ title, content, section, bodyClass = '', scripts = [] }) {
  const nav = NAV.map(([path, label]) =>
    `<a href="${BASE_PATH}/${path}"${path === section ? ' aria-current="page"' : ''}>${label}</a>`).join('\n        ');
  const scriptTags = scripts.map(s =>
    `\n  <script type="module" src="${BASE_PATH}/js/${s}"></script>`).join('');

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <title>${esc(title)} — Uplink Archive</title>
  <link rel="stylesheet" href="${BASE_PATH}/css/style.css">${scriptTags}
</head>
<body class="${bodyClass}">
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="container">
      <div class="nameplate">
        <a href="${BASE_PATH}/" class="site-title">Uplink</a>
        <p class="site-tagline">The newsletter of computer-assisted reporting, 1990–2007</p>
      </div>
      <nav class="site-nav" aria-label="Main">
        ${nav}
      </nav>
    </div>
  </header>
  <main class="container" id="main">
${content}
  </main>
  <footer class="site-footer">
    <div class="container">
      <p>Archive of <cite>Uplink</cite>, published by the National Institute for Computer-Assisted Reporting. <a href="https://github.com/dwillis/uplink">Source and pipeline on GitHub</a></p>
    </div>
  </footer>
</body>
</html>`;
}

export const plural = (n, word) => `${n.toLocaleString('en-US')} ${word}${n === 1 ? '' : 's'}`;

export const yearSpan = ({ first, last }) => (first === last ? `${first}` : `${first}–${last}`);

export const issueLabel = issue => `${issue.month} ${issue.year}`;

export const articleHref = a => `${BASE_PATH}/article/${a.slug}.html`;
export const issueHref = key => `${BASE_PATH}/issues/${key}.html`;
export const topicHref = name => `${BASE_PATH}/topics/${topicSlug(name)}.html`;
export const techHref = t => `${BASE_PATH}/technologies/${t.slug}.html`;
export const authorHref = p => `${BASE_PATH}/authors/${p.slug}.html`;
export const exploreHref = q => `${BASE_PATH}/explore.html?q=${encodeURIComponent(q)}`;

export function authorLinks(article, site, except) {
  return article.authors
    .filter(name => name !== except)
    .map(name => `<a href="${authorHref(site.findAuthor(name))}">${esc(name)}</a>`)
    .join(', ');
}

export function topicBadges(topics) {
  return (topics || []).map(t => `<a href="${topicHref(t)}" class="badge">${esc(t)}</a>`).join('');
}

// Technologies too rare for a page of their own show as plain text.
export function techBadges(article, site) {
  const seen = new Set(article.technologies.map(site.findTech));
  return [...seen].map(t => (t.hasPage
    ? `<a href="${techHref(t)}" class="badge">${esc(t.name)}</a>`
    : `<span class="badge badge--plain">${esc(t.name)}</span>`)).join('');
}

// Names with counts, e.g. "most mentioned technologies".
export function rankedList(pairs, href) {
  return `<ol class="ranked">${pairs.map(([item, count]) => {
    const name = esc(item.name);
    const url = href(item);
    return `<li>${url ? `<a href="${url}">${name}</a>` : `<span>${name}</span>`} <span class="num">${count}</span></li>`;
  }).join('')}</ol>`;
}

export const techHrefIfPage = t => (t.hasPage ? techHref(t) : null);

export const MEASURE_TOGGLE = `<fieldset class="measure" hidden>
  <legend>Show</legend>
  <label><input type="radio" name="measure" value="share" checked> Share of articles</label>
  <label><input type="radio" name="measure" value="count"> Number of articles</label>
</fieldset>`;

export function chartNote(site) {
  const [a, b] = site.partial;
  const count = y => plural(site.issuesPerYear[site.years.indexOf(y)], 'issue');
  return `<p class="footnote">* ${a} and ${b} are partial years (${count(a)} and ${count(b)}), drawn as hollow dots on the larger charts and left out when naming a peak. Shares are of all articles in that year; an item printed both alone and inside a column is counted twice.</p>`;
}
