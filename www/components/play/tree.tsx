'use client';

import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import { useToolPage } from './gestures';
import type { TreeView } from './tree-view';
import type { Files } from './via';

const looks = [
  { id: 'leaf-cards', name: 'Leaf sprays', hint: 'Textured bark, leaves as sprays' },
  { id: 'stylized', name: 'Stylised', hint: 'Flat colour, large leaves' },
  { id: 'fine-leaf', name: 'Fine leaf', hint: 'Every leaf its own shape; the heaviest' },
] as const;
type Look = (typeof looks)[number]['id'];
type Grown = { id?: number; glb?: Uint8Array<ArrayBuffer>; ms?: number; failed?: string; ready?: boolean };

export function Tree() {
  const host = useRef<HTMLDivElement>(null);
  const view = useRef<TreeView | null>(null);
  const ask = useRef<(want: { seed: number; height: number; look: Look }) => void>(() => {});
  const [seed, setSeed] = useState(17);
  const [height, setHeight] = useState(7);
  const [look, setLook] = useState<Look>('leaf-cards');
  const [state, setState] = useState<'loading' | 'ready' | 'failed'>('loading');
  const [busy, setBusy] = useState(false);
  const [grown, setGrown] = useState<{ ms: number; triangles: number }>();
  const [said, setSaid] = useState('');
  useToolPage();

  useEffect(() => {
    let gone = false;
    let worker: Worker | undefined;
    (async () => {
      const [{ TreeView }, { files }] = await Promise.all([import('./tree-view'), fetch('/play/tree.json').then((r) => r.json() as Promise<{ files: Files }>)]);
      if (gone || !host.current) return;
      const v = (view.current = new TreeView(host.current));
      if (process.env.NODE_ENV !== 'production') (window as unknown as { tree: TreeView }).tree = v; // for checks from the console
      // The generator's worker is a plain module beside its Python runtime (compiler/tree/grow.mjs).
      worker = new Worker('/play/grow.mjs', { type: 'module' });
      // One tree at a time; while it grows only the newest request waits.
      let growing = false;
      let waiting: Parameters<typeof ask.current>[0] | undefined;
      let latest = 0;
      ask.current = (want) => {
        if (growing) { waiting = want; return; }
        growing = true;
        setBusy(true);
        worker!.postMessage({ id: ++latest, ...want });
      };
      worker.onmessage = async ({ data }: MessageEvent<Grown>) => {
        if (data.ready) { setState('ready'); return; }
        growing = false;
        if (data.failed) {
          if (data.id === undefined) setState('failed'); // it never started
          setSaid(data.failed);
        } else if (data.glb) {
          const triangles = await v.show(data.glb.buffer);
          setSaid('');
          setGrown({ ms: data.ms!, triangles });
        }
        if (waiting) {
          const next = waiting;
          waiting = undefined;
          ask.current(next);
        } else setBusy(false);
      };
      worker.onerror = () => setState('failed');
      worker.postMessage({ start: files });
    })().catch((e) => { console.error(e); if (!gone) setState('failed'); });
    return () => {
      gone = true;
      worker?.terminate();
      view.current?.dispose();
      view.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (state === 'ready') ask.current({ seed, height, look });
  }, [state, seed, height, look]);

  return (
    <div className="landing fixed inset-0 overflow-hidden bg-ink font-tight text-white antialiased">
      <div ref={host} className="absolute inset-0" />

      <header className="pointer-events-none absolute inset-x-0 top-0 flex h-16 items-center gap-4 px-5">
        <Link href="/" className="pointer-events-auto flex items-center gap-2.5 text-xl font-semibold tracking-tight">
          <img src="/brand/via-mark.svg" alt="" className="h-8 w-8" />
          via
        </Link>
        <span className="ml-auto text-xs tabular-nums text-white/70" role="status">
          {said ? said : grown ? `${grown.triangles.toLocaleString('en')} triangles · generated in ${Math.round(grown.ms)} ms` : ''}
        </span>
        <Link href="/play/" className="pointer-events-auto rounded-full border border-white/20 bg-black/40 px-3.5 py-1.5 text-sm text-white/80 backdrop-blur hover:text-white">
          The valley →
        </Link>
      </header>

      {(state !== 'ready' || !grown) && (
        <p className="absolute inset-0 grid place-items-center px-8 text-center text-sm text-white/80" role="status">
          {state === 'failed' ? 'This browser could not start the tree generator. It needs WebAssembly and WebGL 2.' : state === 'loading' ? 'Starting Python, the language the tree generator is written in…' : 'Generating the first tree…'}
        </p>
      )}

      {state === 'ready' && (
        <div className="pointer-events-none absolute inset-x-0 bottom-0 flex flex-col items-center gap-3 p-3 sm:p-6">
          <p className="max-w-md text-center text-xs text-white/60">The tree generator that ships with via, unchanged, running in this page. Same seed, same tree.</p>
          <div className="pointer-events-auto flex flex-wrap items-center justify-center gap-x-5 gap-y-2 rounded-2xl border border-white/10 bg-black/55 px-4 py-2.5 text-xs text-white/60 backdrop-blur">
            <div className="flex items-center gap-1" role="group" aria-label="Look">
              {looks.map((l) => (
                <button key={l.id} type="button" title={l.hint} aria-pressed={look === l.id} onClick={() => setLook(l.id)} className={`rounded-lg px-2.5 py-1.5 transition ${look === l.id ? 'bg-white text-black' : 'text-white/65 hover:text-white'}`}>
                  {l.name}
                </button>
              ))}
            </div>
            <label className="flex items-center gap-3">
              Height
              <input className="track w-24 sm:w-32" type="range" min={3} max={14} step={0.5} value={height} onChange={(e) => setHeight(Number(e.target.value))} />
              <span className="w-12 whitespace-nowrap tabular-nums text-white/80">{height.toFixed(1)} m</span>
            </label>
            <div className="flex items-center gap-1.5">
              Seed
              <button type="button" aria-label="Previous seed" onClick={() => setSeed((s) => Math.max(0, s - 1))} className="rounded-lg px-2 py-1.5 text-white/65 hover:text-white">‹</button>
              <span className="w-10 text-center tabular-nums text-white/80">{seed}</span>
              <button type="button" aria-label="Next seed" onClick={() => setSeed((s) => s + 1)} className="rounded-lg px-2 py-1.5 text-white/65 hover:text-white">›</button>
              <button type="button" onClick={() => setSeed(Math.floor(Math.random() * 9000) + 1)} className="rounded-lg border border-white/15 px-2.5 py-1.5 text-white/80 hover:text-white">Another</button>
            </div>
            <span className={`h-1.5 w-1.5 rounded-full bg-signal transition-opacity ${busy ? 'opacity-100' : 'opacity-0'}`} aria-hidden />
          </div>
        </div>
      )}
    </div>
  );
}
