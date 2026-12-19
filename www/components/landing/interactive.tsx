'use client';
// The home page's three interactive pieces, as in the original script.
import { useEffect, useState } from 'react';

export function CopyButton({ text, className, children }: { text: string; className: string; children: React.ReactNode }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      className={`group ${className}`}
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setCopied(true);
          setTimeout(() => setCopied(false), 1200);
        } catch {}
      }}
    >
      {children}
      <span className="text-white/40 group-hover:text-white/70">{copied ? 'copied' : 'copy'}</span>
    </button>
  );
}

// One line: nine real builds.
export function Sweep() {
  const [y, setY] = useState(125);
  useEffect(() => {
    for (let v = 125; v <= 165; v += 5) new Image().src = `/assets/sweep/y${v}.webp`;
  }, []);
  return (
    <div className="relative mt-12 overflow-hidden rounded-2xl">
      <img
        src={`/assets/sweep/y${y}.webp`}
        alt="A town whose high street moves north; houses and trees rebuild around it"
        className="aspect-[8/3] w-full object-cover"
      />
      <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/80 to-transparent px-6 pb-6 pt-20">
        <div className="flex flex-wrap items-center gap-x-8 gap-y-4">
          <code className="font-code text-sm text-white/90">
            path = [[45, <span className="text-signal">{y}</span>], [435, <span className="text-signal">{y}</span>]]
          </code>
          <input
            className="track w-full max-w-md flex-1"
            type="range"
            min={125}
            max={165}
            step={5}
            value={y}
            onChange={(e) => setY(Number(e.target.value))}
            aria-label="Move the high street north"
          />
        </div>
      </div>
    </div>
  );
}

// Before / after.
const CASES = [
  { k: 'breakwater', tab: 'City', caption: 'Downtown moves 660 m west. The streets and bridge stay put.', href: '/docs/examples/breakwater/' },
  { k: 'sunspire', tab: 'Island', caption: 'The harbour moves 20 m. Four arches become six.', href: '/docs/examples/sunspire/' },
  { k: 'highwater', tab: 'Valley', caption: 'The water rises 6 m. The shore and forest redraw.', href: '/docs/examples/highwater/' },
];

export function Compare() {
  const [k, setK] = useState(CASES[0].k);
  const [split, setSplit] = useState(50);
  const c = CASES.find((x) => x.k === k)!;
  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-6">
        <h2 className="text-3xl font-semibold tracking-tight sm:text-5xl">Drag to compare.</h2>
        <div className="flex gap-1 rounded-full border border-line p-1 text-sm">
          {CASES.map((x) => (
            <button key={x.k} className="tab rounded-full px-4 py-1.5" aria-selected={x.k === k} onClick={() => setK(x.k)}>
              {x.tab}
            </button>
          ))}
        </div>
      </div>
      <div className="relative mt-12 overflow-hidden rounded-2xl">
        <img className="block aspect-video w-full object-cover" alt="" src={`/assets/compare/${k}-after.webp`} />
        <img
          className="absolute inset-0 h-full w-full object-cover"
          alt=""
          src={`/assets/compare/${k}-before.webp`}
          style={{ clipPath: `inset(0 ${100 - split}% 0 0)` }}
        />
        <div className="pointer-events-none absolute inset-y-0 w-0.5 -translate-x-1/2 bg-white" style={{ left: `${split}%` }}>
          <div className="absolute top-1/2 left-1/2 h-9 w-9 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white shadow-lg" />
        </div>
        <input
          type="range"
          min={0}
          max={100}
          value={split}
          onChange={(e) => setSplit(Number(e.target.value))}
          className="split absolute inset-0 h-full w-full"
          aria-label="Compare before and after"
        />
      </div>
      <p className="mt-4 text-sm text-mute">
        {c.caption}{' '}
        <a className="text-white/70 hover:text-white" href={c.href}>
          Example →
        </a>
      </p>
    </>
  );
}
