// Puts the Play pages' files in public/play/ before the site is built or served. Node only, so
// the host that builds the site needs no Rust and no Python.
//
// Committed, made by compiler/build.sh on a machine that has Rust and Python:
//   public/play/via.wasm      via's compiler, built for the browser
//   compiler/valley/pack/     the valley's model pack, made by examples/highwater's own script
// Written here, ignored by git:
//   public/play/files.json    the valley: its text, libraries and models
//   public/play/tree.json     via's tree generator (lib/vegetation) and the textures it reads
//   public/play/py/           the Python runtime (Pyodide), from the installed npm package
//   public/play/grow.mjs      the worker that runs the tree generator
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const LIB = path.join(ROOT, '../lib');
const VALLEY = path.join(ROOT, 'compiler/valley');
const PACK = path.join(VALLEY, 'pack');
const PLAY = path.join(ROOT, 'public/play');

for (const need of [path.join(PLAY, 'via.wasm'), path.join(PACK, 'pack.toml')]) {
	if (fs.existsSync(need)) continue;
	console.error(`play: ${path.relative(ROOT, need)} is missing. It is committed; to remake it run: sh compiler/build.sh`);
	process.exit(1);
}
const kB = (file) => `${(fs.statSync(file).size / 1e3).toFixed(0)} kB`;
const binary = (disk) => ({ b64: fs.readFileSync(disk).toString('base64') });

// The valley.
const files = {};
const add = (disk, at) => {
	files[at] = disk.endsWith('.glb') ? binary(disk) : fs.readFileSync(disk, 'utf8');
};
add(`${LIB}/ways/kinds.toml`, '/lib/ways/kinds.toml');
add(`${VALLEY}/world.toml`, '/valley/world.toml');
add(`${VALLEY}/lib/brush/kinds.toml`, '/valley/lib/brush/kinds.toml');
add(`${PACK}/lib/lagoon/kinds.toml`, '/valley/lib/lagoon/kinds.toml');
for (const f of fs.readdirSync(PACK).filter((f) => f.endsWith('.glb')).sort()) add(`${PACK}/${f}`, `/valley/${f}`);

// Buildings: the starter pack's own tables, with the facing its models use (the valley pack's
// default differs), so the House tool has something to place.
const starter = fs.readFileSync(`${LIB}/packs/starter.toml`, 'utf8');
let pack = fs.readFileSync(`${PACK}/pack.toml`, 'utf8');
for (const id of ['house_low', 'house_wide', 'barn']) {
	const table = starter.match(new RegExp(`\\[asset\\.${id}\\]\\n(?:(?!\\n\\[asset\\.${id}\\.|\\n\\[)[^\\n]*\\n?)*`))?.[0];
	if (!table) throw new Error(`the starter pack has no ${id}`);
	const lines = table.split('\n').filter((l) => l && !l.startsWith('taxon'));
	pack += `\n${lines.join('\n')}\nfront = "+z"\nsolidity = "solid"\ncollision = "box"\n`;
	add(`${LIB}/packs/starter/${id}.glb`, `/valley/${id}.glb`);
}
files['/valley/pack.toml'] = pack;
fs.mkdirSync(PLAY, { recursive: true });
fs.writeFileSync(path.join(PLAY, 'files.json'), JSON.stringify({ files }));

// The tree page: via's own tree generator (plain Python) with the three stock textures its
// leaf-card look reads.
const tree = {};
for (const part of ['growth', 'appearance']) {
	for (const f of fs.readdirSync(`${LIB}/vegetation/${part}`).filter((f) => f.endsWith('.py')).sort()) {
		tree[`/via/lib/vegetation/${part}/${f}`] = fs.readFileSync(`${LIB}/vegetation/${part}/${f}`, 'utf8');
	}
}
for (const f of ['ridged-bark.png', 'ridged-bark-normal.png', 'leaf-sprays.png']) {
	tree[`/via/lib/packs/vegetation/materials/${f}`] = binary(`${LIB}/packs/vegetation/materials/${f}`);
}
fs.writeFileSync(path.join(PLAY, 'tree.json'), JSON.stringify({ files: tree }));

// The Python runtime that runs the tree generator, and its worker.
const runtime = path.join(PLAY, 'py');
fs.mkdirSync(runtime, { recursive: true });
for (const f of ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']) {
	fs.copyFileSync(path.join(ROOT, 'node_modules/pyodide', f), path.join(runtime, f));
}
fs.copyFileSync(path.join(ROOT, 'compiler/tree/grow.mjs'), path.join(PLAY, 'grow.mjs'));

console.log(`play: valley ${Object.keys(files).length} files (${kB(path.join(PLAY, 'files.json'))}), tree ${Object.keys(tree).length} files (${kB(path.join(PLAY, 'tree.json'))}), Python runtime in place`);
