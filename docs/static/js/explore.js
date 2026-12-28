// The term tracker: loads the archive's text, counts the articles in each
// year that contain each term, and lists them with the term in context.
// The query lives in the URL (?q=foia,privacy) so a chart can be linked to.
import { chartFigure } from './charts.js';
import { enhance } from './charts-ui.js';
import { straighten, termPattern } from './terms.js';

const BASE = new URL('..', import.meta.url).href.replace(/\/$/, '');
const MAX_TERMS = 4;
const PAGE = 50;

const $ = id => document.getElementById(id);
const form = $('explore-form');
const input = $('q');
const status = $('explore-status');
const { years, totals, partial } = JSON.parse(form.dataset.config);

let corpus;       // promise of every article, in date order
let terms = [];
let matches = []; // { article, year, hits: [term indexes] }
let shown = PAGE;
let run = 0;

function loadCorpus() {
  corpus ??= Promise.all(years.map(async year => {
    const res = await fetch(`${BASE}/data/text/${year}.json`);
    if (!res.ok) throw new Error(`${res.status} for ${year}`);
    return (await res.json()).map(a => ({ ...a, year, text: straighten(a.text) }));
  })).then(shards => shards.flat()).catch(err => {
    corpus = undefined; // let the next search try again
    throw err;
  });
  return corpus;
}

function parseTerms(query) {
  const seen = new Set();
  return straighten(query).split(',').map(t => t.trim().replace(/^"|"$/g, '').trim())
    .filter(t => /[\p{L}\p{N}]/u.test(t))
    .filter(t => !seen.has(t.toLowerCase()) && seen.add(t.toLowerCase()));
}

function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}

function snippet(article, pattern) {
  const m = pattern.exec(article.text);
  if (!m) return null; // the term is only in the headline
  let from = Math.max(0, m.index - 110);
  let to = Math.min(article.text.length, m.index + m[0].length + 110);
  if (from > 0) from = article.text.indexOf(' ', from) + 1 || from;
  if (from > m.index) from = m.index;
  if (to < article.text.length) to = Math.max(m.index + m[0].length, article.text.lastIndexOf(' ', to));
  return el('p', '',
    (from > 0 ? '…' : '') + article.text.slice(from, m.index),
    el('mark', '', m[0]),
    article.text.slice(m.index + m[0].length, to) + (to < article.text.length ? '…' : ''));
}

function renderResults() {
  const term = $('filter-term').value;
  const year = $('filter-year').value;
  const list = matches.filter(m =>
    (term === '' || m.hits.includes(Number(term))) && (year === '' || m.article.year === Number(year)));
  const patterns = terms.map(termPattern);
  const out = $('explore-results');
  out.replaceChildren();

  let group = null;
  let groupYear = null;
  for (const { article, hits } of list.slice(0, shown)) {
    if (article.year !== groupYear) {
      groupYear = article.year;
      group = el('ul', 'articles');
      const count = list.filter(m => m.article.year === groupYear).length;
      out.append(el('section', 'year-group',
        el('h3', '', `${groupYear} `, el('span', 'count', String(count))), group));
    }
    const link = el('a', 'headline', article.headline);
    link.href = `${BASE}/article/${article.slug}.html`;
    const which = term === '' ? hits[0] : Number(term);
    const item = el('li', '', link, ' ',
      el('span', 'meta', [article.byline, article.month].filter(Boolean).join(' · ')));
    const quote = snippet(article, patterns[which]);
    if (quote) item.append(quote);
    group.append(item);
  }
  if (!list.length) out.append(el('p', 'muted', 'No articles for this combination.'));
  $('explore-more').hidden = list.length <= shown;
}

function option(value, label) {
  const o = el('option', '', label);
  o.value = value;
  return o;
}

async function search(query) {
  const id = ++run;
  const parsed = parseTerms(query);
  terms = parsed.slice(0, MAX_TERMS);
  $('explore-start').hidden = terms.length > 0;
  if (!terms.length) {
    $('explore-output').hidden = true;
    status.textContent = '';
    return;
  }

  status.textContent = 'Loading the archive’s text…';
  let articles;
  try {
    articles = await loadCorpus();
  } catch (err) {
    console.error(err);
    if (id === run) status.textContent = 'The archive’s text didn’t load. Check your connection and search again.';
    return;
  }
  if (id !== run) return; // a newer search has started

  const patterns = terms.map(termPattern);
  matches = [];
  for (const article of articles) {
    const hits = [];
    patterns.forEach((p, k) => {
      if (p.test(article.text) || p.test(straighten(article.headline))) hits.push(k);
    });
    if (hits.length) matches.push({ article, hits });
  }

  const series = terms.map((name, k) => ({
    name,
    counts: years.map(y => matches.filter(m => m.article.year === y && m.hits.includes(k)).length),
  }));
  const found = series.map(s => `“${s.name}” in ${s.counts.reduce((a, b) => a + b, 0).toLocaleString('en-US')}`);
  status.textContent = `${found.join(', ')} of ${articles.length.toLocaleString('en-US')} articles.${
    parsed.length > MAX_TERMS ? ` Only the first ${MAX_TERMS} terms are charted.` : ''}`;

  $('explore-output').hidden = matches.length === 0;
  if (!matches.length) return;

  $('explore-chart').innerHTML = chartFigure(
    { type: 'line', years, totals, partial, series },
    { title: terms.length === 1 ? `Articles using “${terms[0]}”` : 'Articles using each term', heading: 'h2' });
  enhance($('explore-chart').firstElementChild);

  $('filter-term').replaceChildren(option('', 'Any'), ...terms.map((t, k) => option(String(k), t)));
  $('filter-term').parentElement.hidden = terms.length < 2;
  $('filter-year').replaceChildren(option('', 'All'), ...years
    .filter(y => matches.some(m => m.article.year === y)).map(y => option(String(y), String(y))));
  shown = PAGE;
  renderResults();
}

function searchFromURL() {
  const q = new URLSearchParams(location.search).get('q') || '';
  input.value = q;
  search(q);
}

form.addEventListener('submit', e => {
  e.preventDefault();
  const q = input.value.trim();
  const url = new URL(location.href);
  if (q) url.searchParams.set('q', q);
  else url.searchParams.delete('q');
  if (url.href !== location.href) history.pushState(null, '', url);
  search(q);
});
for (const id of ['filter-term', 'filter-year']) {
  $(id).addEventListener('change', () => { shown = PAGE; renderResults(); });
}
$('explore-more').addEventListener('click', () => { shown += PAGE; renderResults(); });
window.addEventListener('popstate', searchFromURL);
searchFromURL();
