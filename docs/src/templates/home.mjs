import {
  layout, escapeHtml, plural, topicHref, techHref, exploreHref, chartNote, MEASURE_TOGGLE, BASE_PATH,
} from './layout.mjs';
import { chartFigure, formatShare } from '../../static/js/charts.js';

// Each arc follows competing tools for one job, by canonical name.
const ARCS = [
  {
    title: 'Getting the data',
    note: 'Agencies shipped records on nine-track tape, then on CD-ROM, and then posted them online.',
    techs: ['9-track tape', 'CD-ROM', 'World Wide Web'],
  },
  {
    title: 'Databases',
    note: 'The database manager reporters were taught changed every few years.',
    techs: ['Paradox', 'FoxPro', 'Access', 'SQL Server'],
  },
  {
    title: 'Mapping',
    note: 'Desktop mapping began as a niche with rival programs and settled on one.',
    techs: ['Atlas GIS', 'MapInfo', 'ArcView'],
  },
  {
    title: 'Getting online',
    note: 'Before the web there were dial-up bulletin boards and gopher menus.',
    techs: ['modem/BBS', 'gopher', 'Internet'],
  },
];

// Starting points for the term tracker.
export const STARTER_IDEAS = [
  'precision journalism',
  'mainframe, laptop',
  'open records, privacy',
  'campaign finance',
  'racial profiling',
  'scraping',
  'social network analysis',
  'bulletin board, web site',
];

export const starterLinks = () => `<ul class="ideas">${STARTER_IDEAS.map(q =>
  `<li><a href="${exploreHref(q)}">${escapeHtml(q.replace(', ', ' vs. '))}</a></li>`).join('')}</ul>`;

function arcFigure(arc, site) {
  const techs = arc.techs.map(site.findTech).filter(t => t?.hasPage);
  const peaks = techs.map(t => {
    const i = site.years.indexOf(t.peak.year);
    return `<a href="${techHref(t)}">${escapeHtml(t.name)}</a> peaks in ${t.peak.year} (${formatShare(t.counts[i], site.totals[i])})`;
  }).join('; ');
  return `<div class="arc">
${chartFigure({
    type: 'line', years: site.years, totals: site.totals, partial: site.partial,
    series: techs.map(t => ({ name: t.name, counts: t.counts })),
  }, { title: arc.title, note: arc.note })}
<p class="footnote">${peaks}.</p>
</div>`;
}

export function renderHome(site) {
  const base = { years: site.years, totals: site.totals, partial: site.partial };
  const topicCharts = site.trendTopics.map(t => chartFigure(
    { type: 'line', ...base, compact: true, series: [{ name: t.name, counts: t.counts }] },
    { title: t.name, href: topicHref(t.name), table: false }
  )).join('\n');

  const content = `
<section class="intro">
  <h1>How reporters learned to use computers</h1>
  <p><cite>Uplink</cite> was the newsletter of the National Institute for Computer-Assisted Reporting. From ${site.years[0]} to ${site.years[site.years.length - 1]}, reporters used it to tell each other which tools worked, where the data was and how they got the story. This archive holds ${plural(site.articles.length, 'article')} from ${plural(site.issues.length, 'issue')}.</p>
  <form class="track" action="${BASE_PATH}/explore.html">
    <label for="q">Follow a word or phrase through the years</label>
    <div><input id="q" name="q" type="search" placeholder="open records, privacy"><button>Chart it</button></div>
  </form>
  ${starterLinks()}
</section>

<section class="block">
  <h2>Tools that rose and fell</h2>
  <p class="lede">Share of each year’s articles that mention a technology.</p>
  ${MEASURE_TOGGLE}
  <div class="arcs">
${ARCS.map(arc => arcFigure(arc, site)).join('\n')}
  </div>
  <p><a href="${BASE_PATH}/technologies/">All ${site.technologies.length} technologies</a></p>
</section>

<section class="block">
  <h2>What the newsletter covered</h2>
  <p class="lede">Each topic’s share of the year’s articles. Every chart has its own scale, so compare shapes, not heights. An article can have up to three topics.</p>
  <div class="multiples">
${topicCharts}
  </div>
  <p><a href="${BASE_PATH}/topics/">Topics, with the numbers</a></p>
</section>

<section class="block">
  <h2>The size of the newsletter</h2>
  ${chartFigure({ type: 'column', ...base, series: [{ name: 'Articles', counts: site.totals }] },
    { title: 'Articles per year', note: 'Uplink went from monthly to every other month in 2001. Issues run longer in some years, so other charts here use shares.' })}
  <p><a href="${BASE_PATH}/issues/">Browse all ${site.issues.length} issues</a></p>
</section>
${chartNote(site)}`;

  return layout({ title: 'Overview', content, section: '', bodyClass: 'home', scripts: ['charts-ui.js'] });
}
