// Names the engine source the page's compiler is built from, so the site can say when the
// committed public/play/via.wasm is behind. It is git's own names for the engine's crates and
// this crate, as committed; "" where git cannot answer.
//   node compiler/source.mjs        prints it (compiler/build.sh keeps it in compiler/built-from)
import { execFileSync } from 'node:child_process';
import path from 'node:path';

const PARTS = ['crates', 'www/compiler/src', 'www/compiler/Cargo.toml', 'www/compiler/Cargo.lock'];
const repo = path.join(import.meta.dirname, '../..');
const git = (...args) => execFileSync('git', ['-C', repo, ...args], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();

export function source() {
	try {
		const names = git('rev-parse', ...PARTS.map((p) => `HEAD:${p}`)).split('\n').map((n) => n.slice(0, 12)).join(' ');
		return git('status', '--porcelain', '--', ...PARTS) ? `${names} and uncommitted changes` : names;
	} catch {
		return '';
	}
}

if (import.meta.filename === process.argv[1]) console.log(source());
