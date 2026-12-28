import { writeFileSync, mkdirSync, cpSync, rmSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

import { consolidate } from './src/consolidate.mjs';
import { assignAllTopics } from './src/topics.mjs';
import { computeSimilarity } from './src/similarity.mjs';
import { assignAuthors } from './src/authors.mjs';
import { aggregate } from './src/aggregate.mjs';
import { writeExploreData } from './src/explore-data.mjs';
import { writeExports } from './src/exports.mjs';
import { render } from './src/render.mjs';

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = join(__dirname, '..');
const buildDir = join(__dirname, 'build');

// Start clean so pages for renamed or removed entries don't linger.
rmSync(buildDir, { recursive: true, force: true });
mkdirSync(join(buildDir, 'data'), { recursive: true });

console.log('\n=== Step 0: Copying static assets ===');
cpSync(join(__dirname, 'static'), buildDir, { recursive: true });

console.log('\n=== Step 1: Consolidating articles ===');
let articles = consolidate(repoRoot);

console.log('\n=== Step 2: Assigning topics ===');
const { articles: articlesWithTopics, topicNames } = assignAllTopics(articles);
articles = articlesWithTopics;

console.log('\n=== Step 3: Computing similarity ===');
articles = computeSimilarity(articles);

console.log('\n=== Step 4: Aggregating authors, technologies and years ===');
assignAuthors(articles, repoRoot);
const site = aggregate(articles, topicNames);
writeExploreData(site, buildDir);

// Write articles.json (metadata only, no full text)
const articlesLight = articles.map(({ full_text, issue, position, authors, ...rest }) => rest);
writeFileSync(
  join(buildDir, 'data', 'articles.json'),
  JSON.stringify(articlesLight),
  'utf8'
);
console.log(`Written: data/articles.json (${articlesLight.length} articles)`);

console.log('\n=== Step 4b: Writing JSON exports ===');
writeExports(articles, buildDir);

console.log('\n=== Step 5: Rendering HTML ===');
render(site, buildDir);

console.log('\n✓ Build complete! Output in docs/build/');
console.log(`  Total articles: ${articles.length}`);
console.log(`  Total topics: ${site.topics.length}`);
console.log(`  Total technologies: ${site.technologies.length}`);
console.log(`  Total authors: ${site.authors.length}`);
