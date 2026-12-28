import { layout, escapeHtml, chartNote, BASE_PATH, MEASURE_TOGGLE } from './layout.mjs';
import { starterLinks } from './home.mjs';

export function renderExplorePage(site) {
  const config = { years: site.years, totals: site.totals, partial: site.partial };
  const content = `
<header class="page-header">
  <h1>Explore the text</h1>
  <p class="lede">Chart how often a word or phrase appears, and read the articles that use it.</p>
</header>
<form class="track" id="explore-form" data-config="${escapeHtml(JSON.stringify(config))}">
  <label for="q">Up to four words or phrases, separated by commas</label>
  <div><input id="q" name="q" type="search" autocomplete="off" placeholder="open records, privacy"><button>Chart it</button></div>
  <p class="hint">Matches whole words, ignoring capitals; a hyphen and a space are the same. End with * to match word beginnings: <code>scrap*</code></p>
</form>
<noscript><p>This page needs JavaScript to search the archive’s text. The <a href="${BASE_PATH}/technologies/">technology</a> and <a href="${BASE_PATH}/topics/">topic</a> pages work without it.</p></noscript>
<p id="explore-status" role="status"></p>
<div id="explore-start">
  <h2>Ideas to start with</h2>
  ${starterLinks()}
</div>
<div id="explore-output" hidden>
  ${MEASURE_TOGGLE}
  <div id="explore-chart"></div>
  ${chartNote(site)}
  <section class="block">
    <h2>Articles</h2>
    <div class="filters">
      <label>Term <select id="filter-term"></select></label>
      <label>Year <select id="filter-year"></select></label>
    </div>
    <div id="explore-results"></div>
    <button id="explore-more" type="button" hidden>Show more articles</button>
  </section>
</div>`;
  return layout({ title: 'Explore', content, section: 'explore.html', scripts: ['explore.js'] });
}

// search.html was the old search page; keep its links working.
export function renderSearchRedirect() {
  const target = `${BASE_PATH}/explore.html`;
  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Search has moved — Uplink Archive</title>
  <link rel="canonical" href="${target}">
  <meta http-equiv="refresh" content="0; url=${target}">
</head>
<body><p>Search has moved to <a href="${target}">Explore</a>.</p></body>
</html>`;
}
