// Draws the share picture's artwork: Highwater as via builds it, as a contour map.
// Nothing is drawn by hand: the lines are the built height field, the dots are the placed trees.
//   node design/og/contours.mjs [ink] [step]     writes design/og/valley.svg (not committed)
import fs from 'node:fs';
import path from 'node:path';
import { Via } from '../../components/play/via.ts';

const [ink = '#121212', step = '10'] = process.argv.slice(2);
const here = import.meta.dirname;
const play = path.join(here, '../../public/play');
const { files } = JSON.parse(fs.readFileSync(`${play}/files.json`, 'utf8'));
const via = new Via(new WebAssembly.Module(fs.readFileSync(`${play}/via.wasm`)), files);
const built = via.build(files['/valley/world.toml']);
if (!built.ok) throw new Error('the valley did not build');

const { x: x0, y: z0, r: cell, nx, ny: nz } = built.grid;
const h = built.floats.subarray(built.fields.height[0], built.fields.height[0] + built.fields.height[1]);
const at = (i, j) => h[j * nx + i];
// The valley runs north to south; the picture is wide, so north goes to the right.
const px = (x, z) => `${(z - z0).toFixed(1)} ${(x - x0).toFixed(1)}`;

// Marching squares, one level at a time, with the pieces joined end to end into long lines.
function lines(level) {
  const ends = new Map();
  const segs = [];
  const cut = (i0, j0, i1, j1) => {
    const a = at(i0, j0), b = at(i1, j1), t = (level - a) / (b - a);
    return [x0 + (i0 + (i1 - i0) * t) * cell, z0 + (j0 + (j1 - j0) * t) * cell];
  };
  for (let j = 0; j < nz - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]];
    const up = c.map(([a, b]) => at(a, b) >= level);
    const pts = [];
    for (let e = 0; e < 4; e++) if (up[e] !== up[(e + 1) % 4]) pts.push(cut(...c[e], ...c[(e + 1) % 4]));
    for (let k = 0; k + 1 < pts.length; k += 2) segs.push([pts[k], pts[k + 1]]);
  }
  const key = (p) => `${p[0].toFixed(2)},${p[1].toFixed(2)}`;
  segs.forEach((s, n) => { for (const p of s) { const k = key(p); ends.set(k, [...(ends.get(k) ?? []), n]); } });
  const used = new Uint8Array(segs.length);
  const out = [];
  const grow = (line, forward) => {
    for (;;) {
      const tip = forward ? line[line.length - 1] : line[0];
      const next = (ends.get(key(tip)) ?? []).find((n) => !used[n]);
      if (next === undefined) return;
      used[next] = 1;
      const [a, b] = segs[next];
      const other = key(a) === key(tip) ? b : a;
      if (forward) line.push(other); else line.unshift(other);
    }
  };
  segs.forEach((s, n) => { if (used[n]) return; used[n] = 1; const line = [...s]; grow(line, true); grow(line, false); out.push(line); });
  return out.map((l) => `M${l.map((p) => px(...p)).join('L')}`).join('');
}

let top = -Infinity, low = Infinity;
for (const v of h) { top = Math.max(top, v); low = Math.min(low, v); }
const gap = Number(step);
const level = Number(files['/valley/world.toml'].match(/^level\s*=\s*([-\d.]+)/m)[1]);
let svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${(nz - 1) * cell} ${(nx - 1) * cell}" fill="none" stroke="${ink}" stroke-linejoin="round" stroke-linecap="round">`;
svg += `<path d="${lines(level + 0.01)}" stroke-width="1.5"/>`;
for (let v = Math.ceil((level + 1) / gap) * gap; v < top; v += gap) {
  const heavy = Math.round(v / gap) % 5 === 0;
  svg += `<path d="${lines(v)}" stroke-width="${heavy ? 1.15 : 0.55}" stroke-opacity="${heavy ? 0.9 : 0.62}"/>`;
}
const trees = built.instances.filter((i) => ['spruce', 'fir', 'aspen', 'larch'].includes(i[1]));
svg += `<g fill="${ink}" fill-opacity="0.5" stroke="none">${trees.map((i) => `<circle cx="${(i[3] - z0).toFixed(1)}" cy="${(i[2] - x0).toFixed(1)}" r="0.9"/>`).join('')}</g></svg>`;
fs.writeFileSync(path.join(here, 'valley.svg'), svg);
console.log(`valley.svg: ${low.toFixed(0)} to ${top.toFixed(0)} m, a line every ${gap} m, ${trees.length} trees, ${(svg.length / 1e3).toFixed(0)} kB`);
console.log('grid', built.grid, 'instance', JSON.stringify(built.instances[0]));
