// Reorder the technology table.
const body = document.querySelector('#tech-table tbody');
const control = document.querySelector('.sort');

const ORDER = {
  name: (a, b) => a.dataset.name.localeCompare(b.dataset.name),
  first: (a, b) => a.dataset.first - b.dataset.first || ORDER.articles(a, b),
  articles: (a, b) => b.dataset.articles - a.dataset.articles,
};

control.hidden = false;
control.addEventListener('change', e => {
  body.append(...[...body.rows].sort(ORDER[e.target.value]));
});
