import { layout, escapeHtml, issueHref, issueLabel, plural } from './layout.mjs';
import { articleItem } from './article-group.mjs';

export function renderIssueDetail(issue, site) {
  const i = site.issues.indexOf(issue);
  const [prev, next] = [site.issues[i - 1], site.issues[i + 1]];
  const label = issueLabel(issue);

  const content = `
<header class="page-header">
  <h1>${escapeHtml(label)}</h1>
  <p class="lede">${plural(issue.articles.length, 'article')}</p>
</header>
<ul class="articles">
${issue.articles.map(a => articleItem(a, site, { month: false, topics: true })).join('\n')}
</ul>
<nav class="pager" aria-label="Issues">
  ${prev ? `<a href="${issueHref(prev.key)}" rel="prev">← ${escapeHtml(issueLabel(prev))}</a>` : '<span></span>'}
  ${next ? `<a href="${issueHref(next.key)}" rel="next">${escapeHtml(issueLabel(next))} →</a>` : ''}
</nav>`;
  return layout({ title: label, content, section: 'issues/' });
}
