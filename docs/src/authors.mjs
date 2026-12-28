import { readFileSync, existsSync } from 'fs';
import { join } from 'path';

// data/author_aliases.json maps a name (or a whole byline) as printed to:
//   "Canonical Name"      a variant spelling of one person
//   ["Name A", "Name B"]  a joint byline the splitter can't parse
//   ""                    not a person ("The Editor"); left out of the index
export function loadAuthorAliases(repoRoot) {
  const path = join(repoRoot, 'data', 'author_aliases.json');
  if (!existsSync(path)) return new Map();
  return new Map(Object.entries(JSON.parse(readFileSync(path, 'utf8'))));
}

// "A, B and C" -> [A, B, C]. "Richard Dalton, Jr." stays one person.
export function splitByline(byline) {
  return byline
    .replace(/,?\s+(Jr|Sr)\b\.?/g, ' $1.')
    .split(/\s*(?:;|&|,\s*and\s|\sand\s|,)\s*/)
    .map(s => s.trim())
    .filter(Boolean);
}

export function parseAuthors(byline, aliases, used = new Set()) {
  const resolve = name => {
    if (!aliases.has(name)) return null;
    used.add(name);
    return [aliases.get(name)].flat().filter(Boolean);
  };
  const raw = (byline || '').trim();
  if (!raw) return [];
  const names = resolve(raw) || splitByline(raw).flatMap(n => resolve(n) || [n]);
  return [...new Set(names)];
}

const PARTICLES = new Set(['de', 'van', 'von', 'san', 'st.', 'la']);

// "Dick van Eijk" -> { surname: "van Eijk", given: "Dick" }
export function nameParts(name) {
  const words = name.split(/\s+/);
  let suffix = '';
  if (/^(Jr|Sr)\.$/.test(words[words.length - 1])) suffix = ` ${words.pop()}`;
  let i = words.length - 1;
  while (i > 1 && PARTICLES.has(words[i - 1].toLowerCase())) i--;
  return { surname: words.slice(i).join(' '), given: words.slice(0, i).join(' ') + suffix };
}

export function assignAuthors(articles, repoRoot) {
  const aliases = loadAuthorAliases(repoRoot);
  const used = new Set();
  for (const a of articles) a.authors = parseAuthors(a.author_name, aliases, used);
  for (const key of aliases.keys()) {
    if (!used.has(key)) console.warn(`  author alias matches no byline: ${JSON.stringify(key.slice(0, 60))}`);
  }
  return articles;
}
