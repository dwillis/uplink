import {
  layout, escapeHtml, authorHref, rankedList, techHrefIfPage, chartNote, plural, MEASURE_TOGGLE,
} from './layout.mjs';
import { articlesByYear } from './article-group.mjs';
import { chartFigure } from '../../static/js/charts.js';
import { ERAS } from '../aggregate.mjs';

export function renderTopicDetail(topic, site) {
  const eras = ERAS.map(({ from, to }) => {
    const list = topic.articles.filter(a => a.year >= from && a.year <= to);
    return `<div><h3>${from}–${to}</h3>${list.length
      ? rankedList(site.topTech(list, 8), techHrefIfPage)
      : '<p class="muted">No articles.</p>'}</div>`;
  }).join('\n');

  const content = `
<header class="page-header">
  <h1>${escapeHtml(topic.name)}</h1>
  <p class="lede">${plural(topic.articles.length, 'article')}, with its highest share in ${topic.peak.year}.</p>
</header>
${MEASURE_TOGGLE}
${chartFigure({
    type: 'line', years: site.years, totals: site.totals, partial: site.partial,
    series: [{ name: topic.name, counts: topic.counts }],
  }, { title: `${topic.name} by year`, heading: 'h2' })}
${chartNote(site)}

<section class="block">
  <h2>The tools behind it</h2>
  <p class="lede">Technologies mentioned most in these articles, by period.</p>
  <div class="columns">
${eras}
  </div>
</section>

<section class="block">
  <h2>Who wrote about it</h2>
  <div class="ranked-wide">${rankedList(site.topAuthors(topic.articles, 12), authorHref)}</div>
</section>

${articlesByYear(topic.articles, site)}`;
  return layout({ title: topic.name, content, section: 'topics/', scripts: ['charts-ui.js'] });
}
