import { layout, escapeHtml, issueHref, plural } from './layout.mjs';

export function renderIssueList(site) {
  const rows = site.years.map(year => {
    const issues = site.issues.filter(i => i.year === year);
    return `<section class="issue-year">
<h2>${year}</h2>
<ul>${issues.map(i => `<li><a href="${issueHref(i.key)}">${escapeHtml(i.month)} <span class="count">${i.articles.length}</span></a></li>`).join('')}</ul>
</section>`;
  }).join('\n');

  const content = `
<header class="page-header">
  <h1>Issues</h1>
  <p class="lede">${plural(site.issues.length, 'issue')}, with the number of articles in each. Uplink was roughly monthly until 2001, then came out every other month.</p>
</header>
<div class="issue-years">
${rows}
</div>`;
  return layout({ title: 'Issues', content, section: 'issues/' });
}
