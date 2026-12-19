// The files the browser build reads: the island, its brush library, the shipped libraries it
// includes and the starter pack. Text as text, models as base64.
import fs from 'node:fs';
import path from 'node:path';
const here = import.meta.dirname;
const [lib = path.join(here, '.work/src/lib'), commit = ''] = process.argv.slice(2);
const files = {};
const add = (disk, at) => {
  const data = fs.readFileSync(disk);
  files[at] = disk.endsWith('.glb') ? { b64: data.toString('base64') } : data.toString('utf8');
};
for (const name of ['land', 'water', 'ways']) add(`${lib}/${name}/kinds.toml`, `/lib/${name}/kinds.toml`);
add(`${lib}/packs/starter.toml`, '/lib/packs/starter.toml');
add(`${lib}/packs/starter.facts.toml`, '/lib/packs/starter.facts.toml');
for (const f of fs.readdirSync(`${lib}/packs/starter`)) add(`${lib}/packs/starter/${f}`, `/lib/packs/starter/${f}`);
add(`${here}/isle/world.toml`, '/isle/world.toml');
add(`${here}/isle/lib/brush/kinds.toml`, '/isle/lib/brush/kinds.toml');
const out = path.join(here, '../public/play/files.json');
fs.writeFileSync(out, JSON.stringify({ commit, files }));
console.log(`${Object.keys(files).length} files, ${(fs.statSync(out).size / 1e3).toFixed(0)} kB`);
