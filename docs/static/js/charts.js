// Chart rendering shared by the Node build (static SVG in every page) and
// the browser (term tracker, measure toggle, resizing). No dependencies;
// every function returns a string, and all names are escaped here.
//
// A chart spec is plain JSON:
//   { type: 'line' | 'column', years, totals, partial, series: [{ name, counts }],
//     compact?, unit? }
// Line charts can show each series as a share of the year's articles or as
// a count; column charts always show counts.

export function esc(s) {
  return String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

export function formatShare(count, total) {
  if (!total || !count) return '0%';
  const pct = (100 * count) / total;
  return pct < 1 ? '<1%' : `${Math.round(pct)}%`;
}

const round = n => Math.round(n * 10) / 10;

function niceScale(max, compact, whole) {
  const target = compact ? 2 : 4;
  const steps = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000];
  const raw = Math.max(max, whole ? 1 : 2) / target;
  const step = steps.find(s => s >= raw) || Math.ceil(raw / 1000) * 1000;
  const top = Math.max(1, Math.ceil(max / step)) * step;
  const ticks = [];
  for (let v = 0; v <= top; v += step) ticks.push(v);
  return { top, ticks: compact ? [0, top] : ticks };
}

export function plotGeometry(spec, width) {
  const compact = !!spec.compact;
  const n = spec.years.length;
  const m = compact
    ? { top: 10, right: 12, bottom: 22, left: 42 }
    : { top: 14, right: 18, bottom: 28, left: 44 };
  const height = compact ? 130 : 270;
  const band = (width - m.left - m.right) / (spec.type === 'column' ? n : n - 1);
  const x = i => m.left + (spec.type === 'column' ? band * (i + 0.5) : band * i);
  return { m, height, band, x };
}

export function chartSVG(spec, { mode = 'share', width = 760, label = '' } = {}) {
  const { years, totals, partial = [], series, compact } = spec;
  const share = spec.type === 'line' && mode === 'share';
  const value = (s, i) => (share ? (100 * s.counts[i]) / (totals[i] || 1) : s.counts[i]);
  const max = Math.max(...series.flatMap(s => years.map((_, i) => value(s, i))));
  const { top, ticks } = niceScale(max, compact, !share);
  const { m, height, band, x } = plotGeometry(spec, width);
  const y = v => height - m.bottom - (v / top) * (height - m.top - m.bottom);
  const base = y(0);
  const out = [];

  for (const t of ticks) {
    out.push(`<line class="${t === 0 ? 'axis' : 'grid'}" x1="${m.left}" x2="${width - m.right}" y1="${round(y(t))}" y2="${round(y(t))}"/>`);
    out.push(`<text class="tick" x="${m.left - 8}" y="${round(y(t) + 4)}" text-anchor="end">${t.toLocaleString('en-US')}${share ? '%' : ''}</text>`);
  }

  const every = compact ? years.length - 1 : band < 22 ? 4 : band < 36 ? 2 : 1;
  years.forEach((yr, i) => {
    const last = i === years.length - 1;
    if (!(i % every === 0 || last) || (!last && every > 1 && years.length - 1 - i < every && !compact)) return;
    const anchor = compact ? (i === 0 ? 'start' : 'end') : 'middle';
    out.push(`<text class="tick" x="${round(x(i))}" y="${height - 6}" text-anchor="${anchor}">${yr}${partial.includes(yr) ? '*' : ''}</text>`);
  });

  if (spec.type === 'column') {
    const w = Math.min(24, band - 2);
    years.forEach((yr, i) => {
      const v = value(series[0], i);
      if (!v) return;
      const [x0, y0, r] = [x(i) - w / 2, y(v), Math.min(4, w / 2, base - y(v))];
      out.push(`<path class="bar" d="M${round(x0)} ${round(base)}V${round(y0 + r)}q0 ${-r} ${r} ${-r}h${round(w - 2 * r)}q${r} 0 ${r} ${r}V${round(base)}z"/>`);
    });
  } else {
    series.forEach((s, k) => {
      const pts = years.map((_, i) => `${round(x(i))} ${round(y(value(s, i)))}`);
      if (series.length === 1) {
        out.push(`<path class="area" d="M${m.left} ${round(base)}L${pts.join('L')}L${round(x(years.length - 1))} ${round(base)}z"/>`);
      }
      out.push(`<path class="line s${k + 1}" d="M${pts.join('L')}"/>`);
      // Hollow dots: years the archive only partly covers.
      if (!compact) {
        years.forEach((yr, i) => {
          if (partial.includes(yr)) {
            out.push(`<circle class="hollow s${k + 1}" cx="${round(x(i))}" cy="${round(y(value(s, i)))}" r="4"/>`);
          }
        });
      }
    });
  }
  return `<svg class="plot" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(label)}">${out.join('')}</svg>`;
}

export function legend(spec) {
  if (spec.series.length < 2) return '';
  return `<ul class="legend">${spec.series.map((s, k) =>
    `<li><span class="key s${k + 1}"></span>${esc(s.name)}</li>`).join('')}</ul>`;
}

export function chartTable(spec) {
  const { years, totals, partial = [], series } = spec;
  const isShare = spec.type === 'line';
  const head = series.map(s => `<th scope="col">${esc(s.name)}</th>`).join('');
  const rows = years.map((yr, i) => `<tr><th scope="row">${yr}${partial.includes(yr) ? '*' : ''}</th>${series.map(s =>
    `<td>${s.counts[i]}${isShare ? ` <span class="muted">(${formatShare(s.counts[i], totals[i])})</span>` : ''}</td>`).join('')}${isShare ? `<td>${totals[i]}</td>` : ''}</tr>`).join('');
  return `<details class="chart-table"><summary>Show the numbers</summary><div class="table-wrap"><table><thead><tr><th scope="col">Year</th>${head}${isShare ? '<th scope="col">All articles</th>' : ''}</tr></thead><tbody>${rows}</tbody></table></div></details>`;
}

// A complete chart: caption, legend, plot, note, table.
export function chartFigure(spec, { title, href, note = '', table = true, width, heading = 'h3' } = {}) {
  const caption = href ? `<a href="${esc(href)}">${esc(title)}</a>` : esc(title);
  return `<figure class="chart${spec.compact ? ' chart--compact' : ''}" data-chart="${esc(JSON.stringify(spec))}">
<figcaption><${heading}>${caption}</${heading}>${note ? `<p>${esc(note)}</p>` : ''}</figcaption>
${legend(spec)}<div class="plot-wrap">${chartSVG(spec, { label: title, width: width || (spec.compact ? 280 : 760) })}</div>
${table ? chartTable(spec) : ''}</figure>`;
}

export function sparkline(counts, totals) {
  const [w, h] = [110, 24];
  const v = counts.map((c, i) => c / (totals[i] || 1));
  const max = Math.max(...v);
  const pts = v.map((s, i) => `${round((i * (w - 2)) / (v.length - 1) + 1)} ${round(h - 2 - (s / max) * (h - 4))}`);
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true"><path class="line s1" d="M${pts.join('L')}"/></svg>`;
}
