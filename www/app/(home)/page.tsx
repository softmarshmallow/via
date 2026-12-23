import Link from 'next/link';
import type { Metadata } from 'next';
import { githubUrl } from '@/lib/shared';
import { Compare, CopyButton, Sweep } from '@/components/landing/interactive';

const VERSION = '1.0.0a3';
const PIP = `pip install libvia==${VERSION}`;
const TODO = `${githubUrl}/blob/main/TODO.md`;

export const metadata: Metadata = {
  title: { absolute: 'via — a world compiler for games' },
  description: 'Free and open source. Describe a world in TOML; via builds the terrain, geometry and placements your game loads.',
};

const works = [
  { name: 'Godot', logo: 'godotengine', href: '/docs/engines/godot/' },
  { name: 'glTF', logo: 'gltf', href: '/docs/install/#export-a-static-glb' },
  { name: 'Blender', logo: 'blender', href: '/docs/install/#export-a-static-glb' },
  { name: 'Python', logo: 'python', href: '/docs/sdk/python/' },
  { name: 'Unreal', logo: 'unrealengine', href: TODO, planned: true },
  { name: 'Unity', logo: 'unity', href: TODO, planned: true },
  { name: 'OpenUSD', logo: 'openusd', href: TODO, planned: true },
];

const gallery = [
  { name: 'Breakwater', img: 'avenue.webp', href: '/docs/examples/breakwater/', span: 'lg:col-span-2 lg:row-span-2' },
  { name: 'Sand sea', img: 'sand.webp', href: '/docs/examples/dunes/' },
  { name: 'Meadow', img: 'meadow.webp', href: '/docs/examples/vegetation/moss_wall_native/meadow/' },
  { name: 'Stone garden', img: 'cloister.webp', href: '/docs/examples/masonry/garden/' },
  { name: 'Sunspire', img: 'quay.webp', href: '/docs/examples/sunspire/' },
  { name: 'Village', img: 'hollow.jpg', href: '/docs/examples/example/', span: 'lg:col-span-2' },
  { name: 'Highwater', img: 'valley.webp', href: '/docs/examples/highwater/', span: 'lg:col-span-2' },
];

function GitHubIcon({ className }: { className: string }) {
  return <img src="/assets/logos/github.svg" alt="" className={className} />;
}

export default function HomePage() {
  return (
    <div className="landing bg-ink font-tight text-white antialiased">
      <header className="absolute inset-x-0 top-0 z-30">
        <div className="mx-auto flex h-16 max-w-[1400px] items-center gap-8 px-6">
          <Link href="/" className="flex items-center gap-2.5 text-xl font-semibold tracking-tight">
            <img src="/brand/via-mark.svg" alt="" className="h-8 w-8" />
            via
          </Link>
          <nav className="hidden gap-7 text-sm text-white/70 md:flex">
            <Link className="hover:text-white" href="/play/">Play</Link>
            <Link className="hover:text-white" href="/docs/">Docs</Link>
            <Link className="hover:text-white" href="/docs/examples/">Examples</Link>
            <Link className="hover:text-white" href="/docs/spec/build/">Spec</Link>
          </nav>
          <div className="ml-auto flex items-center gap-5 text-sm">
            <a className="flex items-center gap-2 text-white/70 hover:text-white" href={githubUrl} aria-label="via on GitHub">
              <GitHubIcon className="h-5 w-5 opacity-80 invert" />
              <span className="hidden sm:inline">GitHub</span>
            </a>
            <Link className="rounded-full bg-white px-4 py-1.5 font-medium text-black hover:bg-white/90" href="/docs/install/">
              Install
            </Link>
          </div>
        </div>
      </header>

      {/* hero: the film */}
      <section className="relative h-[100svh] min-h-[560px] overflow-hidden">
        <video className="absolute inset-0 h-full w-full object-cover" src="/assets/via.mp4" poster="/assets/film-poster.webp" autoPlay muted loop playsInline />
        <img className="still absolute inset-0 hidden h-full w-full object-cover" src="/assets/breakwater.webp" alt="" />
        <div className="absolute inset-0 bg-gradient-to-b from-black/50 via-transparent to-black/80" />
        <div className="relative mx-auto flex h-full max-w-[1400px] flex-col justify-end px-6 pb-16">
          <a
            href={`${githubUrl}/blob/main/LICENSE`}
            className="mb-6 inline-flex w-fit items-center gap-2 rounded-full border border-white/25 bg-black/30 px-3.5 py-1 text-sm text-white/90 backdrop-blur hover:border-white/50"
          >
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            Free and open source · MIT
          </a>
          <h1 className="max-w-3xl text-5xl font-semibold leading-[1.02] tracking-[-0.03em] sm:text-7xl">
            A world compiler
            <br />
            for games.
          </h1>
          <p className="mt-5 max-w-md text-lg text-white/75">Describe a world in text. Change a line, and the world rebuilds around it.</p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <CopyButton
              text={PIP}
              className="flex items-center gap-3 rounded-full border border-white/25 bg-black/40 py-2.5 pl-5 pr-4 font-code text-sm backdrop-blur hover:border-white/50"
            >
              <span>pip install libvia</span>
            </CopyButton>
            <Link href="/play/" className="rounded-full border border-white/25 bg-black/40 px-5 py-2.5 text-sm backdrop-blur hover:border-white/50">
              Try it in your browser →
            </Link>
            <Link href="/docs/" className="rounded-full px-4 py-2.5 text-sm text-white/80 hover:text-white">
              Read the docs →
            </Link>
          </div>
        </div>
      </section>

      {/* works with */}
      <section className="border-b border-line">
        {/* Icons only until there is room for names; the name stays as the link's label and tooltip. */}
        <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-x-6 gap-y-6 px-6 py-8 sm:justify-start sm:gap-x-9 xl:gap-x-12">
          <span className="hidden text-sm text-mute sm:inline">Works with</span>
          {works.map((w) => {
            const label = w.planned ? `${w.name} (coming soon)` : w.name;
            return (
              <a key={w.name} className={w.planned ? 'logo planned' : 'logo'} href={w.href} aria-label={label} title={label}>
                <img src={`/assets/logos/${w.logo}.svg`} alt="" />
                <span className="hidden xl:inline">{w.name}</span>
                {w.planned && <em className="hidden rounded-full border border-line px-2 py-0.5 text-[11px] not-italic text-mute xl:inline">soon</em>}
              </a>
            );
          })}
        </div>
      </section>

      {/* one line */}
      <section className="mx-auto max-w-[1400px] px-6 pt-32">
        <h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">
          One line moves.
          <br />
          <span className="text-white/40">The town follows.</span>
        </h2>
        <Sweep />
        <p className="mt-4 text-sm text-mute">
          Nine real builds. Nothing placed by hand.{' '}
          <Link className="text-white/70 hover:text-white" href="/docs/examples/demo/">How it&apos;s built →</Link>
        </p>
      </section>

      {/* before / after */}
      <section className="mx-auto max-w-[1400px] px-6 pt-32">
        <Compare />
      </section>

      {/* gallery */}
      <section className="mx-auto max-w-[1400px] px-6 pt-32">
        <div className="flex items-end justify-between gap-6">
          <h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">Examples</h2>
          <Link className="text-sm text-mute hover:text-white" href="/docs/examples/">All 40+ →</Link>
        </div>
        <div className="mt-12 grid auto-rows-[220px] gap-3 sm:grid-cols-2 lg:auto-rows-[260px] lg:grid-cols-4">
          {gallery.map((g) => (
            <Link key={g.name} href={g.href} className={`tile ${g.span ?? ''}`}>
              <img src={`/assets/${g.img}`} alt="" loading="lazy" />
              <span>{g.name}</span>
            </Link>
          ))}
        </div>
      </section>

      {/* text in, world out */}
      <section className="mx-auto max-w-[1400px] px-6 pt-32">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">
              Text in.
              <br />
              <span className="text-white/40">World out.</span>
            </h2>
            <pre className="mt-10 overflow-x-auto rounded-2xl border border-line p-6 font-code text-[13px] leading-6 text-white/70">
              <span className="text-white">[feature.ford]</span>
              {'\non = { ref = "beck", t = '}
              <span className="text-signal">0.8</span>
              {' }   '}
              <span className="text-white/30"># was 0.55</span>
              {'\n\n'}
              <span className="text-white">[feature.lane_west]</span>
              {'\nends_at = "ford"'}
            </pre>
            <p className="mt-4 text-sm text-mute">
              Move the crossing. Both lanes and the cottage follow.{' '}
              <Link className="text-white/70 hover:text-white" href="/docs/examples/ford/">Try it →</Link>
            </p>
          </div>
          <div className="overflow-hidden rounded-2xl bg-white p-4">
            <img src="/assets/ford.svg" alt="Ford before and after: the lanes meet the moved crossing, the cottage follows" className="w-full" />
          </div>
        </div>
      </section>

      {/* install */}
      <section id="install" className="mx-auto max-w-[1400px] px-6 py-32">
        <div className="rounded-3xl border border-line px-8 py-16 text-center sm:px-16">
          <h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">Free and open source.</h2>
          <p className="mt-4 text-mute">MIT licensed. No account, no key, no service.</p>
          <CopyButton
            text={PIP}
            className="mx-auto mt-10 flex items-center gap-4 rounded-full border border-line px-6 py-3 font-code text-sm hover:border-white/40"
          >
            <span>
              <span className="text-mute">$</span> {PIP}
            </span>
          </CopyButton>
          <p className="mt-6 text-sm text-mute">
            macOS · Windows · Linux &nbsp;·&nbsp;{' '}
            <Link className="hover:text-white" href="/docs/install/">Install guide</Link>
          </p>
          <a href={githubUrl} className="mx-auto mt-8 inline-flex items-center gap-2.5 rounded-full bg-white px-5 py-2.5 text-sm font-medium text-black hover:bg-white/90">
            <GitHubIcon className="h-4 w-4" />
            Star on GitHub
          </a>
        </div>
      </section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-x-8 gap-y-3 px-6 py-8 text-sm text-mute">
          <span className="flex items-center gap-2 font-semibold text-white">
            <img src="/brand/via-mark.svg" alt="" className="h-5 w-5" />
            via
          </span>
          <span>{VERSION} · alpha · MIT</span>
          <Link className="hover:text-white" href="/docs/">Docs</Link>
          <a className="flex items-center gap-1.5 hover:text-white" href={githubUrl}>
            <GitHubIcon className="h-4 w-4 opacity-60 invert" />
            GitHub
          </a>
          <a className="hover:text-white" href="/llms.txt">llms.txt</a>
          <Link className="hover:text-white" href="/docs/credits/">Credits</Link>
          <span>Logos are trademarks of their owners; icons from Simple Icons and openusd.org.</span>
        </div>
      </footer>
    </div>
  );
}
