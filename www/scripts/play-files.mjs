// Puts the Play pages' files in public/play/ before the site is built or served. Node only, so
// the host that builds the site needs no Rust and no Python.
//
// The valley is the repository's own example, read as it is on every run: its text from the
// example's folder, its models from the example's own script (run here in Pyodide, the Python
// runtime the tree page already ships). Nothing of it is copied into the site, so it cannot fall
// behind: change the example and the page changes with it.
//
// Committed:   public/play/via.wasm      via's compiler built for the browser (compiler/build.sh),
//              compiler/built-from       and which engine source it was built from
// Written here, ignored by git:
//   public/play/files.json    each world: its text, libraries and models
//   public/play/tree.json     via's tree generator (lib/vegetation) and the textures it reads
//   public/play/py/           the Python runtime (Pyodide), from the installed npm package
//   public/play/grow.mjs      the worker that runs the tree generator
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { loadPyodide } from 'pyodide';

const ROOT = path.resolve(import.meta.dirname, '..');
const REPO = path.join(ROOT, '..');
const LIB = path.join(REPO, 'lib');
const PLAY = path.join(ROOT, 'public/play');

// The worlds the page shows. One entry each; everything else comes from the example.
//   from     the example's folder, whose build.py has prepare(out): it writes world.toml and the models
//   set      top-level keys the page changes (it must answer while you paint)
//   include  libraries the page's tools write with, added to the example's own
//   libs     where those libraries are
//   add      the page's additions, put after the example's text
//   assets   models borrowed from the starter pack, so the House tool has something to place
const WORLDS = {
	valley: {
		from: 'examples/highwater',
		set: { resolution: 4 },
		include: ['ways', 'brush'],
		libs: { '/lib/ways/kinds.toml': `${LIB}/ways/kinds.toml`, '/valley/lib/brush/kinds.toml': `${ROOT}/compiler/valley/lib/brush/kinds.toml` },
		add: `${ROOT}/compiler/valley/page.toml`,
		assets: ['house_low', 'house_wide', 'barn'],
	},
};

const stop = (why) => {
	console.error(`play: ${why}`);
	process.exit(1);
};
if (!fs.existsSync(path.join(PLAY, 'via.wasm'))) stop('public/play/via.wasm is missing. It is committed; to remake it run: sh compiler/build.sh');
const kB = (file) => `${(fs.statSync(file).size / 1e3).toFixed(0)} kB`;
const binary = (disk) => ({ b64: fs.readFileSync(disk).toString('base64') });

// A top-level key of a world's text: the keys before its first table.
function setKey(text, key, value, from) {
	const head = text.search(/^\[/m);
	const line = new RegExp(`^${key}[ \\t]*=.*$`, 'm');
	const at = text.slice(0, head < 0 ? text.length : head).search(line);
	if (at < 0) stop(`${from} no longer states \`${key}\` at its top, which the page sets. See WORLDS in scripts/play-files.mjs`);
	return text.replace(line, `${key} = ${typeof value === 'function' ? value(text.match(line)[0]) : JSON.stringify(value)}`);
}

// The example's own script, unchanged, in the Python runtime. It reads the repository and writes
// to a folder outside it.
const python = await loadPyodide();
python.FS.mkdirTree('/repo');
python.FS.mount(python.FS.filesystems.NODEFS, { root: REPO }, '/repo');
function prepare(from) {
	const out = fs.mkdtempSync(path.join(os.tmpdir(), 'via-play-'));
	python.FS.mkdirTree('/out');
	python.FS.mount(python.FS.filesystems.NODEFS, { root: out }, '/out');
	try {
		python.runPython(`
import importlib, pathlib, sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/repo/${from}')
sys.modules.pop('build', None)
importlib.import_module('build').prepare(pathlib.Path('/out'))
sys.path.remove('/repo/${from}')
`);
	} catch (e) {
		stop(`${from}/build.py did not make its world here:\n${String(e?.message ?? e).trim().split('\n').slice(-3).join('\n')}`);
	}
	python.FS.unmount('/out');
	return out;
}

const files = {};
const texts = {};
for (const [name, world] of Object.entries(WORLDS)) {
	const made = prepare(world.from);
	const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => (e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]));
	for (const disk of walk(made).sort()) {
		const at = `/${name}/${path.relative(made, disk).split(path.sep).join('/')}`;
		files[at] = disk.endsWith('.glb') ? binary(disk) : fs.readFileSync(disk, 'utf8');
	}
	fs.rmSync(made, { recursive: true });
	for (const [at, disk] of Object.entries(world.libs ?? {})) files[at] = fs.readFileSync(disk, 'utf8');

	// The text: the example's own, the keys the page sets, then the page's additions.
	let text = files[`/${name}/world.toml`];
	for (const [key, value] of Object.entries(world.set ?? {})) text = setKey(text, key, value, world.from);
	if (world.include) {
		text = setKey(text, 'include', (line) => JSON.stringify([...new Set([...JSON.parse(line.slice(line.indexOf('=') + 1)), ...world.include])]).replaceAll(',', ', '), world.from);
	}
	const note = `# ${world.from} in the repository, as it is${world.set ? `, with ${Object.entries(world.set).map(([k, v]) => `${k} = ${v}`).join(', ')}` : ''}.\n# Everything you see is built from this text. Change a number and it is built again.\n\n`;
	const added = world.add ? fs.readFileSync(world.add, 'utf8') : '';
	text = `${note}${text.trimEnd()}\n\n${added.slice(Math.max(0, added.indexOf('# ----')))}`;
	files[`/${name}/world.toml`] = texts[name] = text;

	// Borrowed models: the starter pack's own tables, with the facing its models use (this
	// pack's default differs).
	if (world.assets) {
		const starter = fs.readFileSync(`${LIB}/packs/starter.toml`, 'utf8');
		let pack = files[`/${name}/pack.toml`];
		for (const id of world.assets) {
			const table = starter.match(new RegExp(`\\[asset\\.${id}\\]\\n(?:(?!\\n\\[asset\\.${id}\\.|\\n\\[)[^\\n]*\\n?)*`))?.[0];
			if (!table) stop(`the starter pack has no ${id}`);
			const lines = table.split('\n').filter((l) => l && !l.startsWith('taxon'));
			pack += `\n${lines.join('\n')}\nfront = "+z"\nsolidity = "solid"\ncollision = "box"\n`;
			files[`/${name}/${id}.glb`] = binary(`${LIB}/packs/starter/${id}.glb`);
		}
		files[`/${name}/pack.toml`] = pack;
	}
}

// Each world must build with the committed compiler, or the page would open broken. This is
// where an example that has moved past the page, or past the compiler, is caught.
const { Via } = await import('../components/play/via.ts');
const via = new Via(new WebAssembly.Module(fs.readFileSync(path.join(PLAY, 'via.wasm'))), files);
const report = [];
for (const [name, world] of Object.entries(WORLDS)) {
	const built = via.build(texts[name]);
	const errors = built.notes.filter((n) => n.severity === 'error');
	if (!built.ok || errors.length) {
		for (const n of errors) console.error(`   ${n.code} ${n.subject}: ${n.message} | ${n.hint}`);
		stop(`${world.from} does not build for the page. If the example now uses something newer than the committed compiler, run: sh compiler/build.sh. If it now clashes with the page's additions, change ${path.relative(ROOT, world.add ?? '')}`);
	}
	report.push(`${name} (${world.from}) ${built.instances.length} placed in ${built.ms.toFixed(0)} ms`);
}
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

// The Python runtime that runs the tree generator in the page, and its worker.
const runtime = path.join(PLAY, 'py');
fs.mkdirSync(runtime, { recursive: true });
for (const f of ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']) {
	fs.copyFileSync(path.join(ROOT, 'node_modules/pyodide', f), path.join(runtime, f));
}
fs.copyFileSync(path.join(ROOT, 'compiler/tree/grow.mjs'), path.join(PLAY, 'grow.mjs'));

// Say so when the committed compiler is older than the engine in this checkout. Not an error: the
// worlds above built, and the page shows the engine as of the last refresh.
const { source } = await import('../compiler/source.mjs');
const from = fs.existsSync(`${ROOT}/compiler/built-from`) ? fs.readFileSync(`${ROOT}/compiler/built-from`, 'utf8').trim() : '';
const now = source();
if (now && from !== now) console.warn("play: the engine's crates have changed since public/play/via.wasm was built. The page runs the older compiler until someone runs `sh compiler/build.sh` and commits the result.");

console.log(`play: ${report.join('; ')}. files.json ${kB(path.join(PLAY, 'files.json'))}, tree.json ${kB(path.join(PLAY, 'tree.json'))}`);
