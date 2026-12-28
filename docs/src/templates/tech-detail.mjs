import {
  layout, escapeHtml, authorHref, topicHref, exploreHref, rankedList, techHrefIfPage, chartNote, MEASURE_TOGGLE,
} from './layout.mjs';
import { articlesByYear } from './article-group.mjs';
import { termPattern } from '../../static/js/terms.js';
import { chartFigure, formatShare } from '../../static/js/charts.js';

export function renderTechDetail(tech, site) {
  const i = site.years.indexOf(tech.peak.year);
  // Some tags ("modem/BBS") are labels nobody wrote, so searching for them fails.
  const phrase = termPattern(tech.name);
  const inText = tech.articles.some(a => phrase.test(a.full_text));
  const authors = site.topAuthors(tech.articles, 8);
  const content = `
<header class="page-header">
  <h1>${escapeHtml(tech.name)}</h1>
  <dl class="facts">
    <div><dt>First seen</dt><dd>${tech.first}</dd></div>
    <div><dt>Peak</dt><dd>${tech.peak.year} <span class="muted">${formatShare(tech.counts[i], site.totals[i])} of articles</span></dd></div>
    <div><dt>Last seen</dt><dd>${tech.last}</dd></div>
    <div><dt>Articles</dt><dd>${tech.articles.length}</dd></div>
  </dl>
</header>
${MEASURE_TOGGLE}
${chartFigure({
    type: 'line', years: site.years, totals: site.totals, partial: site.partial,
    series: [{ name: tech.name, counts: tech.counts }],
  }, { title: `Articles mentioning ${tech.name}`, heading: 'h2' })}
${chartNote(site)}
${inText ? `<p>To compare it with something else, <a href="${exploreHref(tech.name)}">chart the phrase in Explore</a>, which searches the text instead of the tags.</p>` : ''}

<section class="block columns">
  <div><h2>Mentioned alongside</h2>${rankedList(site.topTech(tech.articles, 8, tech.key), techHrefIfPage)}</div>
  <div><h2>Topics</h2>${rankedList(site.topTopics(tech.articles, 8), t => topicHref(t.name))}</div>
  ${authors.length ? `<div><h2>Who wrote about it</h2>${rankedList(authors, authorHref)}</div>` : ''}
</section>

${articlesByYear(tech.articles, site)}`;
  return layout({ title: tech.name, content, section: 'technologies/', scripts: ['charts-ui.js'] });
}
