// Progressive enhancement for the charts already in the page: redraw at the
// container's real width, switch between share and count, and show values on
// hover or with the arrow keys.
import { chartSVG, plotGeometry, formatShare } from './charts.js';

let mode = 'share';
const redraws = new Set();

const tip = document.createElement('div');
tip.className = 'tooltip';
tip.setAttribute('role', 'status');
tip.hidden = true;
document.body.append(tip);

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

export function enhance(figure) {
  const spec = JSON.parse(figure.dataset.chart);
  const wrap = figure.querySelector('.plot-wrap');
  const label = figure.querySelector('figcaption h2, figcaption h3')?.textContent || '';
  let active = -1;
  let drawnWidth = 0;

  function draw() {
    drawnWidth = Math.max(240, Math.floor(wrap.clientWidth));
    wrap.innerHTML = chartSVG(spec, { mode, width: drawnWidth, label });
    hide();
  }

  function hide() {
    active = -1;
    tip.hidden = true;
    wrap.querySelector('.crosshair')?.remove();
  }

  function show(i) {
    const svg = wrap.querySelector('svg');
    const { m, height, x } = plotGeometry(spec, drawnWidth);
    active = i;
    svg.querySelector('.crosshair')?.remove();
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
    line.setAttribute('class', 'crosshair');
    for (const [k, v] of Object.entries({ x1: x(i), x2: x(i), y1: m.top, y2: height - m.bottom })) {
      line.setAttribute(k, v);
    }
    svg.append(line);

    const year = spec.years[i];
    tip.replaceChildren(el('p', 'tooltip__year', `${year}${spec.partial?.includes(year) ? ' (partial year)' : ''}`));
    spec.series.forEach((s, k) => {
      const row = el('p', 'tooltip__row');
      const share = spec.type === 'line';
      row.append(
        el('span', `key s${k + 1}`),
        el('strong', '', share && mode === 'share' ? formatShare(s.counts[i], spec.totals[i]) : String(s.counts[i])),
        el('span', '', share ? `${s.name}: ${s.counts[i]} of ${spec.totals[i]} articles` : s.name)
      );
      tip.append(row);
    });
    tip.hidden = false;
    const box = svg.getBoundingClientRect();
    const px = box.left + (x(i) / drawnWidth) * box.width;
    const flip = px + 14 + tip.offsetWidth > document.documentElement.clientWidth;
    tip.style.left = `${Math.max(4, flip ? px - tip.offsetWidth - 14 : px + 14) + window.scrollX}px`;
    tip.style.top = `${box.top + 8 + window.scrollY}px`;
  }

  wrap.tabIndex = 0;
  wrap.setAttribute('role', 'group');
  wrap.setAttribute('aria-label', `${label}. Use the left and right arrow keys to read each year.`);
  wrap.addEventListener('pointermove', e => {
    const box = wrap.getBoundingClientRect();
    const { x } = plotGeometry(spec, drawnWidth);
    const px = ((e.clientX - box.left) / box.width) * drawnWidth;
    let best = 0;
    spec.years.forEach((_, i) => { if (Math.abs(x(i) - px) < Math.abs(x(best) - px)) best = i; });
    if (best !== active) show(best);
  });
  wrap.addEventListener('pointerleave', hide);
  wrap.addEventListener('blur', hide);
  wrap.addEventListener('keydown', e => {
    const last = spec.years.length - 1;
    if (e.key === 'ArrowRight') show(Math.min(last, active + 1));
    else if (e.key === 'ArrowLeft') show(active < 0 ? last : Math.max(0, active - 1));
    else if (e.key === 'Escape') hide();
    else return;
    e.preventDefault();
  });

  const observer = new ResizeObserver(() => {
    if (!figure.isConnected) {
      observer.disconnect();
      redraws.delete(draw);
    } else if (Math.floor(wrap.clientWidth) !== drawnWidth) {
      draw();
    }
  });
  observer.observe(wrap);
  redraws.add(draw);
  draw();
}

for (const toggle of document.querySelectorAll('.measure')) {
  toggle.hidden = false;
  toggle.addEventListener('change', e => {
    mode = e.target.value;
    redraws.forEach(draw => draw());
  });
}
document.querySelectorAll('figure.chart').forEach(enhance);
