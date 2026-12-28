import { writeFileSync, mkdirSync } from 'fs';
import { join } from 'path';

// The term tracker matches phrases in the browser, so it needs the text
// itself. One file per year lets the browser fetch them in parallel.
// Whitespace is collapsed so a phrase still matches across a line break.
export function writeExploreData(site, buildDir) {
  const dir = join(buildDir, 'data', 'text');
  mkdirSync(dir, { recursive: true });
  for (const year of site.years) {
    const records = site.articles.filter(a => a.year === year).map(a => ({
      slug: a.slug,
      headline: a.headline,
      byline: a.authors.join(', '),
      month: a.month,
      text: a.full_text.replace(/\s+/g, ' ').trim(),
    }));
    writeFileSync(join(dir, `${year}.json`), JSON.stringify(records), 'utf8');
  }
  console.log(`Written: ${site.years.length} text files for the term tracker`);
}
