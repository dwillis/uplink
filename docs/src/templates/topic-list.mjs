import { layout, topicHref, chartNote, plural, MEASURE_TOGGLE } from './layout.mjs';
import { chartFigure } from '../../static/js/charts.js';

export function renderTopicList(site) {
  const charts = site.topics.map(t => chartFigure({
    type: 'line', compact: true, years: site.years, totals: site.totals, partial: site.partial,
    series: [{ name: t.name, counts: t.counts }],
  }, { title: t.name, href: topicHref(t.name), note: `${plural(t.articles.length, 'article')}, highest in ${t.peak.year}` })).join('\n');

  const content = `
<header class="page-header">
  <h1>Topics</h1>
  <p class="lede">Every article has one to three topics. Each chart has its own scale, so compare shapes, not heights.</p>
</header>
${MEASURE_TOGGLE}
<div class="multiples">
${charts}
</div>
${chartNote(site)}`;
  return layout({ title: 'Topics', content, section: 'topics/', scripts: ['charts-ui.js'] });
}
