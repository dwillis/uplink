import slugify from 'slugify';

// Topic slugs are published URLs: do not change this rule.
export function topicSlug(topic) {
  return topic.toLowerCase().replace(/[^a-z0-9]+/g, '-');
}

export function techSlug(name) {
  return slugify(
    name.replace(/\+/g, ' plus ').replace(/#/g, ' sharp ').replace(/[/.]/g, '-'),
    { lower: true, strict: true }
  );
}

export function authorSlug(name) {
  return slugify(name, { lower: true, strict: true });
}

// Give each item a unique slug. Items are visited in name order, so the
// result doesn't depend on article order; a clash gets -2, -3 and so on.
export function assignSlugs(items, slugFn) {
  const used = new Set();
  const byName = [...items].sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  for (const item of byName) {
    const base = slugFn(item.name) || 'item';
    let slug = base;
    for (let n = 2; used.has(slug); n++) slug = `${base}-${n}`;
    used.add(slug);
    item.slug = slug;
  }
}
