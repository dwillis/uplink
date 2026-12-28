import { layout, escapeHtml, authorHref, plural, yearSpan } from './layout.mjs';

const initial = p => p.surname.normalize('NFD')[0].toUpperCase();

export function renderAuthorList(site) {
  const letters = [...new Set(site.authors.map(initial))].sort();
  const top = [...site.authors].sort((a, b) => b.articles.length - a.articles.length).slice(0, 12);

  const item = p => `<li><a href="${authorHref(p)}"><b>${escapeHtml(p.surname)}</b>${p.given ? `, ${escapeHtml(p.given)}` : ''}</a> <span class="meta">${p.articles.length > 1 ? `${p.articles.length} · ` : ''}${yearSpan(p)}</span></li>`;

  const groups = letters.map(l => `<section class="letter" id="${l}">
<h2>${l}</h2>
<ul>${site.authors.filter(p => initial(p) === l).map(item).join('\n')}</ul>
</section>`).join('\n');

  const content = `
<header class="page-header">
  <h1>Authors</h1>
  <p class="lede">${site.authors.length} people with a byline, the number of articles they wrote (if more than one) and the years they span. Another ${plural(site.unsigned, 'item')} ran without a person’s name.</p>
</header>
<section class="block">
  <h2>Most articles</h2>
  <ol class="ranked ranked--wide">${top.map(p => `<li><a href="${authorHref(p)}">${escapeHtml(p.name)}</a> <span class="num">${p.articles.length}</span></li>`).join('')}</ol>
</section>
<nav class="jump" aria-label="Jump to letter">${letters.map(l => `<a href="#${l}">${l}</a>`).join('')}</nav>
<div class="letters">
${groups}
</div>`;
  return layout({ title: 'Authors', content, section: 'authors/' });
}
