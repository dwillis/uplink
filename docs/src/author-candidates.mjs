// Lists bylines that may be the same person, for curating
// data/author_aliases.json. Prints only; run after new issues are added:
//   node docs/src/author-candidates.mjs
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import { consolidate } from './consolidate.mjs';
import { assignAuthors, nameParts } from './authors.mjs';

const repoRoot = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const seen = new Map();
for (const a of assignAuthors(consolidate(repoRoot), repoRoot)) {
  for (const name of a.authors) {
    if (!seen.has(name)) seen.set(name, { n: 0, where: new Set() });
    const s = seen.get(name);
    s.n++;
    if (a.authors.length === 1 && a.affiliation) s.where.add(a.affiliation);
  }
}

const plain = s => s.normalize('NFD').replace(/[^a-z]/gi, '').toLowerCase();

function distance(a, b) {
  let row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const next = [i];
    for (let j = 1; j <= b.length; j++) {
      next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    }
    row = next;
  }
  return row[b.length];
}

const names = [...seen.keys()].sort();
for (let i = 0; i < names.length; i++) {
  for (let j = i + 1; j < names.length; j++) {
    const [a, b] = [names[i], names[j]];
    const [pa, pb] = [nameParts(a), nameParts(b)];
    const sameSurname = plain(pa.surname) === plain(pb.surname);
    const sameInitial = plain(pa.given)[0] === plain(pb.given)[0];
    const nearMatch = distance(plain(a), plain(b)) <= 2;
    const contains = plain(a).startsWith(plain(b)) || plain(b).startsWith(plain(a));
    if ((sameSurname && sameInitial) || nearMatch || contains) {
      const show = n => `${n} (${seen.get(n).n}; ${[...seen.get(n).where].join(' | ') || 'no affiliation'})`;
      console.log(`${show(a)}\n  ~ ${show(b)}`);
    }
  }
}
