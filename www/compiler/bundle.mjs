// The files the browser build reads: the valley, its libraries and its model pack.
// The world is Highwater (examples/highwater). Its pack is made by that example's own script,
// then three buildings from the starter pack are added so the House tool has something to place.
//   node bundle.mjs [lib] [commit]        PYTHON=python3.12 (3.10 or later)
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
const here = import.meta.dirname;
const [lib = path.join(here, '../../lib'), commit = ''] = process.argv.slice(2);
const repo = path.join(here, '../..');
const made = path.join(here, 'target/valley');
fs.rmSync(made, { recursive: true, force: true });
fs.mkdirSync(made, { recursive: true });
execFileSync(process.env.PYTHON ?? 'python3', ['-c', 'import sys, pathlib; sys.path.insert(0, sys.argv[1]); import build; build.prepare(pathlib.Path(sys.argv[2]))', path.join(repo, 'examples/highwater'), made], { stdio: 'inherit' });

const files = {};
const add = (disk, at) => {
  const data = fs.readFileSync(disk);
  files[at] = disk.endsWith('.glb') ? { b64: data.toString('base64') } : data.toString('utf8');
};
for (const name of ['ways']) add(`${lib}/${name}/kinds.toml`, `/lib/${name}/kinds.toml`);
add(`${here}/valley/world.toml`, '/valley/world.toml');
add(`${here}/valley/lib/brush/kinds.toml`, '/valley/lib/brush/kinds.toml');
add(`${made}/lib/lagoon/kinds.toml`, '/valley/lib/lagoon/kinds.toml');
for (const f of fs.readdirSync(made).filter((f) => f.endsWith('.glb'))) add(`${made}/${f}`, `/valley/${f}`);

// Buildings: the starter pack's own tables, with the facing its models use (the valley pack's default differs).
const starter = fs.readFileSync(`${lib}/packs/starter.toml`, 'utf8');
let pack = fs.readFileSync(`${made}/pack.toml`, 'utf8');
for (const id of ['house_low', 'house_wide', 'barn']) {
  const table = starter.match(new RegExp(`\\[asset\\.${id}\\]\\n(?:(?!\\n\\[asset\\.${id}\\.|\\n\\[)[^\\n]*\\n?)*`))?.[0];
  if (!table) throw new Error(`the starter pack has no ${id}`);
  const lines = table.split('\n').filter((l) => l && !l.startsWith('taxon'));
  pack += `\n${lines.join('\n')}\nfront = "+z"\nsolidity = "solid"\ncollision = "box"\n`;
  add(`${lib}/packs/starter/${id}.glb`, `/valley/${id}.glb`);
}
files['/valley/pack.toml'] = pack;

const out = path.join(here, '../public/play/files.json');
fs.writeFileSync(out, JSON.stringify({ commit, files }));
console.log(`${Object.keys(files).length} files, ${(fs.statSync(out).size / 1e3).toFixed(0)} kB`);
