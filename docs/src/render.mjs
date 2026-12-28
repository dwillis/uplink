import { writeFileSync, mkdirSync } from 'fs';
import { join, dirname } from 'path';
import { renderHome } from './templates/home.mjs';
import { renderIssueList } from './templates/issue-list.mjs';
import { renderIssueDetail } from './templates/issue-detail.mjs';
import { renderTopicList } from './templates/topic-list.mjs';
import { renderTopicDetail } from './templates/topic-detail.mjs';
import { renderTechList } from './templates/tech-list.mjs';
import { renderTechDetail } from './templates/tech-detail.mjs';
import { renderAuthorList } from './templates/author-list.mjs';
import { renderAuthorDetail } from './templates/author-detail.mjs';
import { renderArticleDetail } from './templates/article-detail.mjs';
import { renderExplorePage, renderSearchRedirect } from './templates/explore-page.mjs';
import { renderDataPage } from './templates/data-page.mjs';

export function render(site, buildDir) {
  const write = (path, html) => {
    const file = join(buildDir, path);
    mkdirSync(dirname(file), { recursive: true });
    writeFileSync(file, html, 'utf8');
  };
  const writeSet = (dir, items, pageName, renderPage) => {
    for (const item of items) write(`${dir}/${pageName(item)}.html`, renderPage(item, site));
    console.log(`Written: ${items.length} pages in ${dir}/`);
  };
  const slug = item => item.slug;

  write('index.html', renderHome(site));
  write('explore.html', renderExplorePage(site));
  write('search.html', renderSearchRedirect());
  write('data.html', renderDataPage(site));

  write('issues/index.html', renderIssueList(site));
  writeSet('issues', site.issues, i => i.key, renderIssueDetail);

  write('topics/index.html', renderTopicList(site));
  writeSet('topics', site.topics, slug, renderTopicDetail);

  write('technologies/index.html', renderTechList(site));
  writeSet('technologies', site.technologies.filter(t => t.hasPage), slug, renderTechDetail);

  write('authors/index.html', renderAuthorList(site));
  writeSet('authors', site.authors, slug, renderAuthorDetail);

  writeSet('article', site.articles, slug, renderArticleDetail);
}
