import { escapeHtml, articleHref, authorLinks, topicBadges } from './layout.mjs';

// Above this many articles a page lists headlines only, to stay light.
const SUMMARY_LIMIT = 120;

function clip(text, max) {
  if (text.length <= max) return text;
  return `${text.slice(0, text.lastIndexOf(' ', max))}…`;
}

export function articleItem(a, site, { summary = true, month = true, topics = false, author } = {}) {
  const names = authorLinks(a, site, author);
  const meta = [author && names ? `with ${names}` : names, month ? escapeHtml(a.month) : ''].filter(Boolean).join(' · ');
  return `<li><a class="headline" href="${articleHref(a)}">${escapeHtml(a.headline)}</a>${meta ? ` <span class="meta">${meta}</span>` : ''}${summary && a.summary ? `<p>${escapeHtml(clip(a.summary, 200))}</p>` : ''}${topics ? `<div>${topicBadges(a.topics)}</div>` : ''}</li>`;
}

// Articles under year headings, oldest first, with links to jump by year.
// `author` is whose page this is: their own name is left off each item.
export function articlesByYear(articles, site, { author } = {}) {
  const summary = articles.length <= SUMMARY_LIMIT;
  const years = site.years
    .map(year => [year, articles.filter(a => a.year === year)])
    .filter(([, list]) => list.length > 0);

  const jump = years.length > 3
    ? `<nav class="jump" aria-label="Jump to year">${years.map(([y]) => `<a href="#y${y}">${y}</a>`).join('')}</nav>`
    : '';

  const groups = years.map(([year, list]) => `<section class="year-group" id="y${year}">
<h3>${year} <span class="count">${list.length}</span></h3>
<ul class="articles">
${list.map(a => articleItem(a, site, { summary, author })).join('\n')}
</ul>
</section>`).join('\n');

  return `<section class="block">
<h2>Articles</h2>
${jump}
${groups}
</section>`;
}
