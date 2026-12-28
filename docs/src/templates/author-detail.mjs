import { layout, escapeHtml, topicHref, rankedList, techHrefIfPage, plural, yearSpan } from './layout.mjs';
import { articlesByYear } from './article-group.mjs';

export function renderAuthorDetail(author, site) {
  const tech = site.topTech(author.articles, 10);
  const content = `
<header class="page-header">
  <h1>${escapeHtml(author.name)}</h1>
  <p class="lede">${plural(author.articles.length, 'article')}, ${yearSpan(author)}</p>
</header>
<section class="block columns">
  ${author.affiliations.length ? `<div><h2>Affiliation</h2><ul class="ranked">${author.affiliations.map(f =>
    `<li><span>${escapeHtml(f.name)}</span> <span class="num">${yearSpan(f)}</span></li>`).join('')}</ul></div>` : ''}
  <div><h2>Topics</h2>${rankedList(site.topTopics(author.articles, 8), t => topicHref(t.name))}</div>
  ${tech.length ? `<div><h2>Technologies</h2>${rankedList(tech, techHrefIfPage)}</div>` : ''}
</section>
${articlesByYear(author.articles, site, { author: author.name })}`;
  return layout({ title: author.name, content, section: 'authors/' });
}
