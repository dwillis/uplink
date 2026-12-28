// Phrase matching shared by the term tracker and the build.

export const straighten = s => s.replace(/[‘’]/g, "'").replace(/[“”]/g, '"');

// Whole words, case-insensitive; spaces and hyphens are interchangeable, and
// a trailing * matches the beginning of a word.
export function termPattern(term) {
  const prefix = term.endsWith('*');
  const body = straighten(term).replace(/\*+$/, '').trim()
    .split(/[\s-]+/).filter(Boolean)
    .map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
    .join('[\\s-]+');
  return new RegExp(`(?<![\\p{L}\\p{N}])${body}${prefix ? '' : '(?![\\p{L}\\p{N}])'}`, 'iu');
}
