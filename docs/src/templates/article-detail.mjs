import {
  layout, escapeHtml, topicBadges, techBadges, authorLinks, articleHref, issueHref, issueLabel, BASE_PATH,
} from './layout.mjs';

function similarArticleItem(sim, articleMap) {
  const a = articleMap.get(sim.slug);
  if (!a) return '';
  return `<li class="similar-item">
  <a href="${articleHref(a)}">${escapeHtml(a.headline)}</a>
  <span class="similar-meta">${escapeHtml(a.month)} ${a.year}</span>
</li>`;
}

function formatFullText(text) {
  if (!text) return '<p><em>Full text not available.</em></p>';
  // Split into paragraphs on double newlines or single newlines
  const paragraphs = text
    .split(/\n\n+/)
    .map(p => p.replace(/\n/g, ' ').trim())
    .filter(p => p.length > 0);

  if (paragraphs.length <= 1) {
    // Single block — try to split on sentence boundaries for readability
    const sentences = text.replace(/([.!?])\s+/g, '$1\n').split('\n');
    const chunks = [];
    let chunk = [];
    for (const s of sentences) {
      chunk.push(s);
      if (chunk.join(' ').length > 400) {
        chunks.push(chunk.join(' '));
        chunk = [];
      }
    }
    if (chunk.length) chunks.push(chunk.join(' '));
    return chunks.map(c => `<p>${escapeHtml(c.trim())}</p>`).join('\n');
  }

  return paragraphs.map(p => `<p>${escapeHtml(p)}</p>`).join('\n');
}

export function renderArticleDetail(article, site) {
  const issue = site.issues.find(i => i.key === article.issue);
  const idx = issue.articles.indexOf(article);
  const [prev, next] = [issue.articles[idx - 1], issue.articles[idx + 1]];
  const tech = techBadges(article, site);

  const similar = (article.similar || []).map(s => similarArticleItem(s, site.bySlug)).join('\n');
  // Bylines that aren't a person's name ("The Editor") have no author page.
  const byline = authorLinks(article, site) || escapeHtml(article.author_name);
  const role = [article.author_title, article.affiliation].filter(Boolean).map(escapeHtml).join(', ');

  const content = `
<article class="article-detail">
  <header class="article-header">
    ${article.kicker ? `<p class="kicker">${escapeHtml(article.kicker)}</p>` : ''}
    <h1>${escapeHtml(article.headline)}</h1>
    <p class="article-byline">
      ${byline ? `<span class="author">${byline}</span>` : ''}
      ${role ? `<span>${role}</span>` : ''}
      <a href="${issueHref(issue.key)}">${escapeHtml(issueLabel(issue))}</a>
    </p>
  </header>
  ${article.summary ? `<div class="article-summary"><p>${escapeHtml(article.summary)}</p></div>` : ''}
  <div class="article-body">
    ${formatFullText(article.full_text)}
  </div>
</article>
<aside class="article-side">
  <section><h2>Topics</h2>${topicBadges(article.topics)}</section>
  ${tech ? `<section><h2>Technologies</h2>${tech}</section>` : ''}
  ${similar ? `<section><h2>Similar articles</h2><ul class="similar-list">${similar}</ul></section>` : ''}
  <p><a href="${BASE_PATH}/article/${escapeHtml(article.slug)}.json">This article as JSON</a></p>
</aside>
<nav class="pager" aria-label="In this issue">
  ${prev ? `<a href="${articleHref(prev)}" rel="prev">← ${escapeHtml(prev.headline)}</a>` : '<span></span>'}
  ${next ? `<a href="${articleHref(next)}" rel="next">${escapeHtml(next.headline)} →</a>` : ''}
</nav>`;

  return layout({ title: article.headline, content, section: 'issues/', bodyClass: 'article-page' });
}
