import { layout, escapeHtml, techHref, articleHref } from './layout.mjs';
import { sparkline } from '../../static/js/charts.js';
import { TECH_PAGE_MIN } from '../aggregate.mjs';

const byName = (a, b) => a.name.localeCompare(b.name, 'en', { sensitivity: 'base' });

export function renderTechList(site) {
  const major = site.technologies.filter(t => t.hasPage)
    .sort((a, b) => a.first - b.first || b.articles.length - a.articles.length);
  const minor = site.technologies.filter(t => !t.hasPage).sort(byName);

  const rows = major.map(t => `<tr data-name="${escapeHtml(t.name.toLowerCase())}" data-first="${t.first}" data-articles="${t.articles.length}">
<th scope="row"><a href="${techHref(t)}">${escapeHtml(t.name)}</a></th><td>${t.first}</td><td>${t.peak.year}</td><td>${t.last}</td><td>${t.articles.length}</td><td>${sparkline(t.counts, site.totals)}</td></tr>`).join('\n');

  const tail = minor.map(t => `<li>${escapeHtml(t.name)} ${t.articles.map(a =>
    `<a href="${articleHref(a)}" title="${escapeHtml(a.headline)}">${a.year}</a>`).join(', ')}</li>`).join('\n');

  const content = `
<header class="page-header">
  <h1>Technologies</h1>
  <p class="lede">Software, hardware, file formats and data services named in the articles. In order of first appearance, the list reads as a history of the newsroom computer.</p>
</header>
<fieldset class="sort" hidden>
  <legend>Order by</legend>
  <label><input type="radio" name="sort" value="first" checked> First appearance</label>
  <label><input type="radio" name="sort" value="name"> Name</label>
  <label><input type="radio" name="sort" value="articles"> Most articles</label>
</fieldset>
<div class="table-wrap">
<table class="tech-table" id="tech-table">
<thead><tr><th scope="col">Technology</th><th scope="col">First</th><th scope="col">Peak</th><th scope="col">Last</th><th scope="col">Articles</th><th scope="col">Share, ${site.years[0]}–${site.years[site.years.length - 1]}</th></tr></thead>
<tbody>
${rows}
</tbody>
</table>
</div>
<p class="footnote">Peak is the year with the highest share of articles, leaving out ${site.partial.join(' and ')}, which are partial years. Each line has its own scale.</p>

<section class="block">
  <h2>Mentioned once or twice</h2>
  <p class="lede">${minor.length} technologies in fewer than ${TECH_PAGE_MIN} articles. Each year links to the article.</p>
  <ul class="tail">
${tail}
  </ul>
</section>`;
  return layout({ title: 'Technologies', content, section: 'technologies/', scripts: ['sort.js'] });
}
