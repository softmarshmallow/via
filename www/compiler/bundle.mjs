// Makes the valley's model pack, the one part of the Play pages' files that needs Python.
// The world is Highwater (examples/highwater); its pack is made by that example's own script.
// The result, compiler/valley/pack/, is committed, so the host that builds the site needs no
// Python: scripts/play-files.mjs puts everything together there with Node alone.
//   node bundle.mjs        PYTHON=python3.12 (3.10 or later)
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
const here = import.meta.dirname;
const repo = path.join(here, '../..');
const made = path.join(here, 'valley/pack');
fs.rmSync(made, { recursive: true, force: true });
fs.mkdirSync(made, { recursive: true });
execFileSync(process.env.PYTHON ?? 'python3', ['-c', 'import sys, pathlib; sys.path.insert(0, sys.argv[1]); import build; build.prepare(pathlib.Path(sys.argv[2]))', path.join(repo, 'examples/highwater'), made], { stdio: 'inherit' });
// The page has its own copy of the world's text (compiler/valley/world.toml), with its additions.
fs.rmSync(path.join(made, 'world.toml'), { force: true });
console.log(`valley pack: ${fs.readdirSync(made).filter((f) => f.endsWith('.glb')).length} models`);
