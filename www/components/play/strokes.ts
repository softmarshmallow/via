// What each tool writes. The page never edits the land itself: it adds text, and the compiler builds it.

export type Tool = 'hill' | 'hollow' | 'road' | 'house' | 'water' | 'look';
export type P = [number, number];
const n = (v: number) => String(Math.round(v * 10) / 10);
const point = (p: P) => `[${n(p[0])}, ${n(p[1])}]`;
type Box = [number, number, number, number];
/** The world's own extent, read from its text. */
function extent(world: string): Box {
  const m = /^extent\s*=\s*\[([^\]]+)\]/m.exec(world)?.[1].split(',').map(Number);
  return m?.length === 4 && m.every(Number.isFinite) ? (m as Box) : [0, 0, 224, 224];
}
const hold = (p: P, edge: number, box: Box): P => p.map((v, k) => Math.round(Math.min(box[k + 2] - edge, Math.max(box[k] + edge, v)))) as P;

/** The water level the text states, and the text with another. */
export function level(world: string): number {
  return Number(/^level\s*=\s*(-?[\d.]+)/m.exec(world)?.[1] ?? 0);
}
export function withLevel(world: string, to: number): string {
  return world.replace(/^(level\s*=\s*)-?[\d.]+/m, `$1${n(to)}`);
}

/** Fewest points that stay within `slack` metres of the drawn line (Ramer, Douglas and Peucker). */
function simplify(line: P[], slack: number): P[] {
  if (line.length < 3) return line;
  const [a, b] = [line[0], line[line.length - 1]];
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
  let far = 0, at = 0;
  for (let i = 1; i < line.length - 1; i++) {
    const p = line[i];
    const off = length < 1e-6 ? Math.hypot(p[0] - a[0], p[1] - a[1]) : Math.abs((b[0] - a[0]) * (a[1] - p[1]) - (a[0] - p[0]) * (b[1] - a[1])) / length;
    if (off > far) [far, at] = [off, i];
  }
  return far <= slack ? [a, b] : [...simplify(line.slice(0, at + 1), slack).slice(0, -1), ...simplify(line.slice(at), slack)];
}

function tidy(line: P[], edge: number, slack: number, box: Box): P[] {
  const held = line.map((p) => hold(p, edge, box)).filter((p, i, all) => !i || p[0] !== all[i - 1][0] || p[1] !== all[i - 1][1]);
  return simplify(held, slack).filter((p, i, all) => !i || p[0] !== all[i - 1][0] || p[1] !== all[i - 1][1]);
}

function nextId(world: string, word: string): string {
  let i = 1;
  while (new RegExp(`^\\[\\w+\\.${word}_${i}\\]`, 'm').test(world)) i++;
  return `${word}_${i}`;
}

type Road = { id: string; path: P[] };
/** The roads in the text, each with the points it is drawn through. */
export function roads(world: string): Road[] {
  const found: Road[] = [];
  for (const block of world.split(/^(?=\[)/m)) {
    const id = /^\[feature\.(\w+)\]/.exec(block)?.[1];
    if (!id || !/^kind\s*=\s*"lane"/m.test(block)) continue;
    const list = /^path\s*=\s*(\[\[.*\]\])/m.exec(block)?.[1];
    try {
      const path = JSON.parse(list ?? '[]') as P[];
      const from = /^starts_at\s*=\s*"(\w+)"/m.exec(block)?.[1];
      const fork = from && new RegExp(`^\\[feature\\.${from}\\]\\non = \\{ ref = "(\\w+)", t = ([\\d.]+) \\}`, 'm').exec(world);
      const on = fork && found.find((r) => r.id === fork[1]);
      if (on) path.unshift(along(on.path, Number(fork[2])));
      if (path.length > 1) found.push({ id, path });
    } catch { /* half-typed text: the compiler reports it */ }
  }
  return found;
}

function along(path: P[], t: number): P {
  const legs = path.slice(1).map((p, i) => Math.hypot(p[0] - path[i][0], p[1] - path[i][1]));
  let left = t * legs.reduce((a, b) => a + b, 0);
  for (let i = 0; i < legs.length; i++) {
    if (left <= legs[i]) return [0, 1].map((k) => path[i][k] + ((path[i + 1][k] - path[i][k]) * left) / (legs[i] || 1)) as P;
    left -= legs[i];
  }
  return path[path.length - 1];
}

/** The nearest place on any road: how far along it, and how far to its left. */
function nearest(world: string, p: P) {
  let best: { id: string; t: number; d: number; left: boolean } | undefined;
  for (const road of roads(world)) {
    const legs = road.path.slice(1).map((q, i) => Math.hypot(q[0] - road.path[i][0], q[1] - road.path[i][1]));
    const total = legs.reduce((a, b) => a + b, 0);
    let before = 0;
    legs.forEach((leg, i) => {
      const [a, b] = [road.path[i], road.path[i + 1]];
      const [dx, dy] = [b[0] - a[0], b[1] - a[1]];
      const u = Math.min(1, Math.max(0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (leg * leg || 1)));
      const d = Math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy);
      if (!best || d < best.d) best = { id: road.id, t: (before + u * leg) / total, d, left: dx * (p[1] - a[1]) - dy * (p[0] - a[0]) > 0 };
      before += leg;
    });
  }
  return best;
}

const houses = ['house_low', 'house_wide', 'barn'];

/** The text one stroke adds to `world`, or '' when the stroke says nothing yet. */
export function write(world: string, tool: Tool, line: P[], size: number, amount: number): string {
  if (!line.length || tool === 'look' || tool === 'water') return '';
  const box = extent(world);
  if (tool === 'hill' || tool === 'hollow') {
    const path = tidy(line, 4, 3, box);
    const place = path.length > 1 ? `path = [${path.map(point).join(', ')}]` : `at = ${point(path[0])}`;
    return `\n[feature.${nextId(world, tool)}]\nkind = "${tool}"\n${place}\n${tool === 'hill' ? 'height' : 'depth'} = ${n(amount)}\nsize = ${n(size)}\n`;
  }
  if (tool === 'road') {
    const path = tidy(line, 26, 3, box);
    const start = nearest(world, line[0]);
    const id = nextId(world, 'road');
    if (start && start.d < 7 && start.t > 0.03 && start.t < 0.97) {
      const rest = path.filter((p) => Math.hypot(p[0] - line[0][0], p[1] - line[0][1]) > 9);
      if (!rest.length) return '';
      const fork = nextId(world, 'fork');
      return `\n[feature.${fork}]\non = { ref = "${start.id}", t = ${start.t.toFixed(3)} }\n\n[feature.${id}]\nkind = "lane"\nsmooth = true\nstarts_at = "${fork}"\npath = [${rest.map(point).join(', ')}]\n`;
    }
    if (path.length < 2 || Math.hypot(path[0][0] - path[path.length - 1][0], path[0][1] - path[path.length - 1][1]) < 9) return '';
    return `\n[feature.${id}]\nkind = "lane"\nsmooth = true\npath = [${path.map(point).join(', ')}]\n`;
  }
  const p = hold(line[line.length - 1], 20, box);
  const id = nextId(world, 'house');
  const asset = houses[(Number(id.split('_')[1]) - 1) % houses.length];
  const road = nearest(world, p);
  const place = road && road.d < 26
    ? `on = { ref = "${road.id}", t = ${road.t.toFixed(3)}, offset = ${road.left ? '' : '-'}${n(Math.max(9, road.d))} }\nface = "toward"`
    : `at = ${point(p)}\nface = 180`;
  return `\n[instance.${id}]\nasset = "${asset}"\nground = "yard"\n${place}\n`;
}
