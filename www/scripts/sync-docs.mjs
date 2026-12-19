// Mirror via's user-facing Markdown into the Fumadocs content folder (content/docs, served under /docs),
// and copy the home page's pictures and film from docs/reports/ into public/assets/.
//
//   VIA_REPO  path to a via checkout   (default: .., the repository this site lives in)
//   VIA_REF   commit, tag or branch    (default: HEAD)
//
// Reads the repository with `git show REF:path`, so the working tree is never touched and the
// site documents exactly one commit. Everything it writes is generated and ignored by git.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const REPO = path.resolve(process.env.VIA_REPO ?? path.join(ROOT, '..'));
const REF = process.env.VIA_REF ?? 'HEAD';
const GITHUB = 'https://github.com/softmarshmallow/via';
const CONTENT = path.join(ROOT, 'content/docs');
const MEDIA = path.join(ROOT, 'public/repo');
const ASSETS = path.join(ROOT, 'public/assets');
// The home page's pictures and film: copied, not committed twice.
const HOME_MEDIA = ['via.mp4', 'breakwater.webp', 'avenue.webp', 'sand.webp', 'meadow.webp', 'cloister.webp', 'quay.webp', 'hollow.jpg', 'valley.webp', 'ford.svg'];

const git = (args, encoding = 'utf8') =>
	execFileSync('git', ['-C', REPO, ...args], { encoding, maxBuffer: 1 << 30 });

const sha = git(['rev-parse', '--verify', `${REF}^{commit}`]).trim();
const files = git(['ls-tree', '-r', '--name-only', sha]).split('\n').filter(Boolean);
const fileSet = new Set(files);
const read = (p) => git(['show', `${sha}:${p}`]);
const readBytes = (p) => git(['show', `${sha}:${p}`], 'buffer');

// Which pages the site carries. Plans, research, reports and the ledger stay in the repo.
const INCLUDE = [
	/^docs\/(README|install|faq|charter|layers|challenges|sdk-workflow|distribution)\.md$/,
	/^docs\/reference\/[^/]+\.md$/,
	/^spec\/[^/]+\.md$/,
	/^examples\/.+\.md$/,
	/^engines\/godot\/README\.md$/,
	/^sdk\/python\/README\.md$/,
	/^lib\/[^/]+\/README\.md$/,
	/^tools\/conformance\/README\.md$/,
	/^(CONTRIBUTING|ASSETS)\.md$/,
];
// Where a page would collide or read badly at its repository path.
const OVERRIDE = {
	'ASSETS.md': 'credits',
	'CONTRIBUTING.md': 'contributing',
	'tools/conformance/README.md': 'spec/conformance-runner',
	'docs/reference/diagnostics.md': 'diagnostics',
	'docs/README.md': '',
};
// The sidebar: the root meta.json lists every top-level item in order (Fumadocs page conventions).
const SIDEBAR = [
	'---Start---', 'index', 'install', 'faq', 'sdk-workflow', 'distribution', 'diagnostics', 'charter', 'layers', 'challenges',
	'---Use your world---', 'engines/godot', 'sdk/python', 'lib',
	'---Reference---', 'examples', 'spec',
	'---Project---', 'contributing', 'credits', `external:[Roadmap and open work](${GITHUB}/blob/main/TODO.md)`,
];
// Page titles that read badly as the repository writes them.
const TITLES = { 'engines/godot/README.md': 'Godot loader', 'sdk/python/README.md': 'Python SDK' };
const FOLDER_TITLES = { lib: 'Libraries', examples: 'Examples', spec: 'Specification' };

const MEDIA_EXT = /\.(png|jpe?g|gif|webp|svg|mp4|webm)$/i;

const pages = files.filter((f) => INCLUDE.some((re) => re.test(f)));
const pageSet = new Set(pages);

/** Repository path of a page -> slug without extension, e.g. examples/ford/README.md -> examples/ford.
 *  The repo's docs/ folder is the root of the site's docs, so docs/install.md -> install. */
function slugOf(p) {
	if (p in OVERRIDE) return OVERRIDE[p];
	if (p.startsWith('docs/')) p = p.slice(5);
	const dir = path.posix.dirname(p);
	const base = path.posix.basename(p, '.md');
	if (base === 'README') return dir;
	return path.posix.join(dir, base.toLowerCase());
}
function urlOf(p) {
	return `/docs${slugOf(p) ? `/${slugOf(p)}` : ''}`;
}
// A README becomes <dir>/index.md only when other pages live under <dir>; otherwise <dir>.md, so the
// sidebar shows one page instead of a group holding one page. Both give the URL /<dir>/.
function outFileOf(p) {
	const slug = slugOf(p);
	if (!slug) return path.join(CONTENT, 'index.md');
	const dir = path.posix.dirname(p);
	const hasChildren = pages.some((q) => q !== p && q.startsWith(`${dir}/`));
	const isIndex = path.posix.basename(p) === 'README.md' && !(p in OVERRIDE) && hasChildren;
	return path.join(CONTENT, isIndex ? `${slug}/index.md` : `${slug}.md`);
}

const stats = { pages: 0, internal: 0, github: 0, media: 0, missing: [] };
const copied = new Set();

/** Rewrite one link target found in `from`. */
function rewrite(target, from) {
	if (!target || /^(https?:|mailto:|#|\/|data:)/i.test(target)) return target;
	const [rawPath, ...rest] = target.split('#');
	const hash = rest.length ? `#${rest.join('#')}` : '';
	let resolved = path.posix.normalize(path.posix.join(path.posix.dirname(from), decodeURI(rawPath)));
	const isDir = rawPath.endsWith('/') || (!fileSet.has(resolved) && files.some((f) => f.startsWith(`${resolved}/`)));
	resolved = resolved.replace(/\/$/, '');

	if (pageSet.has(resolved)) { stats.internal++; return urlOf(resolved) + hash; }
	if (isDir && pageSet.has(`${resolved}/README.md`)) { stats.internal++; return urlOf(`${resolved}/README.md`) + hash; }
	if (fileSet.has(resolved) && MEDIA_EXT.test(resolved)) {
		if (!copied.has(resolved)) {
			const out = path.join(MEDIA, resolved);
			fs.mkdirSync(path.dirname(out), { recursive: true });
			fs.writeFileSync(out, readBytes(resolved));
			copied.add(resolved);
			stats.media++;
		}
		return `/repo/${resolved}`;
	}
	stats.github++;
	if (isDir) return `${GITHUB}/tree/${sha}/${resolved}${hash}`;
	if (!fileSet.has(resolved)) stats.missing.push(`${from} -> ${target}`);
	return `${GITHUB}/blob/${sha}/${resolved}${hash}`;
}

// Plain Markdown drops raw HTML, so a <picture> or <img> becomes a Markdown image (the <img> inside wins).
function htmlImages(text) {
	return text
		.replace(/<picture>[\s\S]*?(<img\b[^>]*>)[\s\S]*?<\/picture>/g, '$1')
		.replace(/<img\b([^>]*)>/g, (_, attrs) => {
			const get = (k) => (attrs.match(new RegExp(`\\b${k}="([^"]*)"`)) ?? [])[1] ?? '';
			return `![${get('alt')}](${get('src')})`;
		});
}

function transform(md, from) {
	// Split off fenced code so links inside code stay as written.
	const parts = md.split(/(^```[\s\S]*?^```)/m);
	for (let i = 0; i < parts.length; i += 2) {
		parts[i] = htmlImages(parts[i])
			// [text](target "title") and ![alt](target)
			.replace(/\]\(\s*<?([^)\s>]+)>?(\s+"[^"]*")?\s*\)/g, (_, t, title = '') => `](${rewrite(t, from)}${title})`)
			// [label]: target
			.replace(/^(\s*\[[^\]]+\]:\s*)(\S+)/gm, (_, lead, t) => lead + rewrite(t, from))
			// HTML src/href
			.replace(/\b(src|href)="([^"]+)"/g, (_, attr, t) => `${attr}="${rewrite(t, from)}"`)
			// HTML srcset (one URL per <source> here)
			.replace(/\bsrcset="([^"]+)"/g, (_, t) => `srcset="${t.split(',').map((s) => {
				const [u, ...d] = s.trim().split(/\s+/);
				return [rewrite(u, from), ...d].join(' ');
			}).join(', ')}"`);
	}
	return parts.join('');
}

function frontmatter(md, from) {
	const lines = md.split('\n');
	let title = path.posix.basename(from, '.md');
	const h1 = lines.findIndex((l) => /^#\s+\S/.test(l));
	if (h1 !== -1 && lines.slice(0, h1).every((l) => !l.trim() || l.startsWith('<!--'))) {
		title = lines[h1].replace(/^#\s+/, '').replace(/`/g, '').trim();
		lines.splice(h1, 1);
	}
	if (from === 'README.md' || title === 'README') title = path.posix.dirname(from);
	if (TITLES[from]) title = TITLES[from];
	const fm = [
		'---',
		`title: ${JSON.stringify(title)}`,
		`source: ${JSON.stringify(from)}`,
		`# Generated from ${from} at ${sha}. Edit the repository, not this file.`,
		'---',
		'',
	];
	return fm.join('\n') + lines.join('\n');
}

fs.rmSync(CONTENT, { recursive: true, force: true });
fs.rmSync(MEDIA, { recursive: true, force: true });

for (const p of pages) {
	const out = outFileOf(p);
	fs.mkdirSync(path.dirname(out), { recursive: true });
	fs.writeFileSync(out, frontmatter(transform(read(p), p), p));
	stats.pages++;
}

for (const name of HOME_MEDIA) {
	const from = `docs/reports/${name}`;
	if (!fileSet.has(from)) throw new Error(`the home page needs ${from}, which is not in ${sha}`);
	fs.mkdirSync(ASSETS, { recursive: true });
	fs.writeFileSync(path.join(ASSETS, name), readBytes(from));
}

// Sidebar order and folder names.
fs.writeFileSync(path.join(CONTENT, 'meta.json'), JSON.stringify({ pages: SIDEBAR }, null, 2));
for (const [dir, title] of Object.entries(FOLDER_TITLES)) {
	if (fs.existsSync(path.join(CONTENT, dir))) fs.writeFileSync(path.join(CONTENT, dir, 'meta.json'), JSON.stringify({ title }, null, 2));
}

fs.writeFileSync(path.join(ROOT, 'lib/repo.json'), JSON.stringify({ repo: GITHUB, ref: REF, sha }, null, 2) + '\n');

console.log(`via docs: ${stats.pages} pages from ${sha.slice(0, 10)} (${REF}); ` +
	`${stats.internal} site links, ${stats.github} GitHub links, ${stats.media} media files, ${HOME_MEDIA.length} home page files`);
if (stats.missing.length) {
	console.log(`  ${stats.missing.length} links point at files missing in the repository:`);
	for (const m of stats.missing.slice(0, 15)) console.log(`   ${m}`);
}
