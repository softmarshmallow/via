// The files the browser build reads: the valley, its libraries and its model pack; and, for the
// tree page, via's tree generator.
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

// The tree page: via's own tree generator (lib/vegetation, plain Python) with the three stock
// textures its leaf-card look reads, and the Python runtime that runs it in the browser.
const tree = {};
for (const part of ['growth', 'appearance']) {
  for (const f of fs.readdirSync(`${lib}/vegetation/${part}`).filter((f) => f.endsWith('.py'))) {
    tree[`/via/lib/vegetation/${part}/${f}`] = fs.readFileSync(`${lib}/vegetation/${part}/${f}`, 'utf8');
  }
}
for (const f of ['ridged-bark.png', 'ridged-bark-normal.png', 'leaf-sprays.png']) {
  tree[`/via/lib/packs/vegetation/materials/${f}`] = { b64: fs.readFileSync(`${lib}/packs/vegetation/materials/${f}`).toString('base64') };
}
const treeOut = path.join(here, '../public/play/tree.json');
fs.writeFileSync(treeOut, JSON.stringify({ commit, files: tree }));
const runtime = path.join(here, '../public/play/py');
fs.mkdirSync(runtime, { recursive: true });
for (const f of ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']) {
  fs.copyFileSync(path.join(here, '../node_modules/pyodide', f), path.join(runtime, f));
}
fs.copyFileSync(path.join(here, 'tree/grow.mjs'), path.join(here, '../public/play/grow.mjs'));
console.log(`tree: ${Object.keys(tree).length} files, ${(fs.statSync(treeOut).size / 1e3).toFixed(0)} kB, and the Python runtime`);
