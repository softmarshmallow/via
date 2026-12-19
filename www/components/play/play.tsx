'use client';

import Link from 'next/link';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useToolPage } from './gestures';
import { level, withLevel, write, type P, type Tool } from './strokes';
import type { Built, Files, Note } from './via';
import type { View } from './view';

const tools: { id: Tool; name: string; hint: string; colour: number; icon: string }[] = [
  { id: 'hill', name: 'Raise', hint: 'Drag to raise the land', colour: 0xffffff, icon: 'M2 17 8.5 6l4 6.5L15 9l5 8z' },
  { id: 'hollow', name: 'Dig', hint: 'Drag to dig; below the water level it floods', colour: 0x7fd4e8, icon: 'M2 6c4 0 4 10 9 10s5-10 9-10' },
  { id: 'road', name: 'Road', hint: 'Drag a road; start on another to branch off it', colour: 0xffc27a, icon: 'M7 19C7 12 15 12 15 5M4 19C4 10 12 11 12 5' },
  { id: 'house', name: 'House', hint: 'Click to build; near a road, it faces the road', colour: 0xff9d7a, icon: 'M3 11 11 4l8 7M5.5 9.5V18h11V9.5' },
  { id: 'water', name: 'Water', hint: 'Raise the water: the shore, the gravel and the forest follow', colour: 0x7fd4e8, icon: 'M2 8c3-3 6 3 9 0s6 3 9 0M2 14c3-3 6 3 9 0s6 3 9 0' },
  { id: 'look', name: 'Look', hint: 'Drag to turn the view', colour: 0xffffff, icon: 'M2 11s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6zM11 8.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z' },
];
const LINE = 18; // px, the text panel's line height
// via asks who owns the place where two drawn paths cross, which matters for roads. Brush marks are
// meant to overlap, so that one message is left out when a hill or a hollow is one of the two.
const overlap = (n: Note) => n.code === 'geom.unowned_crossing' && /`(hill|hollow)_\d+`/.test(n.message);
const shapes = (tool: Tool) => tool === 'hill' || tool === 'hollow';

export function Play() {
  const host = useRef<HTMLDivElement>(null);
  const area = useRef<HTMLTextAreaElement>(null);
  const view = useRef<View | null>(null);
  const ask = useRef<(world: string) => void>(() => {});
  const text = useRef('');
  const first = useRef('');
  const past = useRef<string[]>([]);
  const typing = useRef(0);

  const [world, setWorld] = useState('');
  const [tool, setTool] = useState<Tool>('hill');
  const [size, setSize] = useState(34);
  const [amount, setAmount] = useState(16);
  const [built, setBuilt] = useState<Pick<Built, 'ok' | 'ms'> & { placed: number; notes: Note[] }>();
  const [state, setState] = useState<'loading' | 'ready' | 'failed'>('loading');
  const [fresh, setFresh] = useState<[from: number, lines: number, key: number]>([0, 0, 0]);
  const [scroll, setScroll] = useState(0);
  const [touched, setTouched] = useState(false);
  const [open, setOpen] = useState(true);
  const [fingers, setFingers] = useState(false); // a touch screen: say how two fingers move the view
  useEffect(() => setFingers(matchMedia('(pointer: coarse)').matches), []);
  const brush = useRef({ tool, size, amount });
  brush.current = { tool, size, amount };

  const change = useCallback((next: string, from?: string) => {
    if (next === text.current) return;
    text.current = next;
    setWorld(next);
    ask.current(next);
    if (from !== undefined) {
      const start = from.split('\n').length;
      setFresh(([, , key]) => [start, Math.max(0, next.split('\n').length - start - 1), key + 1]);
      requestAnimationFrame(() => area.current && (area.current.scrollTop = area.current.scrollHeight));
    }
  }, []);

  const undo = useCallback(() => {
    const back = past.current.pop();
    if (back === undefined) return;
    change(back);
    setFresh(([, , key]) => [0, 0, key]);
  }, [change]);

  // Start the compiler and the view.
  useEffect(() => {
    let gone = false;
    let worker: Worker | undefined;
    (async () => {
      const compiled = fetch('/play/via.wasm').then(async (r) => {
        if (!r.ok) throw new Error(`via.wasm: ${r.status}`);
        return WebAssembly.compile(await r.arrayBuffer());
      });
      const [{ View }, { files }, module] = await Promise.all([
        import('./view'),
        fetch('/play/files.json').then((r) => r.json() as Promise<{ files: Files }>),
        compiled,
      ]);
      if (gone || !host.current) return;
      const v = (view.current = new View(host.current));
      if (process.env.NODE_ENV !== 'production') (window as unknown as { view: View }).view = v; // for checks from the console
      await v.load(files);
      if (gone) return v.dispose();

      worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
      worker.postMessage({ start: { module, files } });
      // One build at a time; while it runs only the newest text waits.
      let busy = false;
      let waiting: string | undefined;
      ask.current = (next) => {
        if (busy) { waiting = next; return; }
        busy = true;
        worker!.postMessage({ world: next });
      };
      worker.onmessage = ({ data }: MessageEvent<{ built: Built }>) => {
        const b = data.built;
        busy = false;
        v.show(b);
        setBuilt({ ok: b.ok, ms: b.ms, placed: b.instances.length, notes: b.notes.filter((n) => !overlap(n)) });
        setState('ready');
        if (waiting !== undefined) {
          const next = waiting;
          waiting = undefined;
          ask.current(next);
        }
      };
      worker.onerror = () => setState('failed');
      first.current = files['/valley/world.toml'] as string;
      change(first.current);
    })().catch((e) => { console.error(e); if (!gone) setState('failed'); });
    return () => {
      gone = true;
      worker?.terminate();
      view.current?.dispose();
      view.current = null;
    };
  }, [change]);

  useToolPage();

  // Painting: the stroke is text from its first point, and the world is rebuilt from that text.
  useEffect(() => {
    if (state !== 'ready' || !view.current) return;
    const v = view.current;
    const canvas = v.canvas;
    let line: P[] = [];
    let before: string | null = null;
    const fingers = new Set<number>();

    const ring = (p: P | null) => {
      const { tool, size } = brush.current;
      const radius = shapes(tool) ? size : tool === 'house' ? 7 : 3.5;
      v.cursor(tool === 'look' || tool === 'water' ? null : p, radius, tools.find((t) => t.id === tool)!.colour);
    };
    const apply = () => {
      const { tool, size, amount } = brush.current;
      const added = write(before!, tool, line, size, amount);
      change(before! + added, before!);
    };
    // A finger waits a moment before it paints: if a second finger joins, it was a gesture.
    let waiting: ReturnType<typeof setTimeout> | null = null;
    let crowd = false; // more than one finger since the screen was last clear
    const start = () => {
      waiting = null;
      if (crowd || !line.length) return;
      before = text.current;
      past.current.push(before);
      if (past.current.length > 200) past.current.shift();
      apply();
    };
    const down = (e: PointerEvent) => {
      fingers.add(e.pointerId);
      if (fingers.size > 1) { // two fingers move the view (touch.ts): no stroke
        crowd = true;
        if (waiting !== null) { clearTimeout(waiting); waiting = null; }
        if (before !== null) { change(before); past.current.pop(); before = null; setFresh(([, , key]) => [0, 0, key]); }
        ring(null);
        return;
      }
      if (e.button !== 0 || brush.current.tool === 'look' || brush.current.tool === 'water') return;
      const p = v.pick(e.clientX, e.clientY);
      if (!p) return;
      canvas.setPointerCapture(e.pointerId);
      line = [p];
      setTouched(true);
      ring(p);
      if (e.pointerType === 'touch') waiting = setTimeout(start, 110);
      else start();
    };
    const move = (e: PointerEvent) => {
      if (fingers.size > 1 || crowd) return;
      const p = v.pick(e.clientX, e.clientY);
      ring(p);
      if (!p || (before === null && waiting === null)) return;
      const end = line[line.length - 1];
      if (Math.hypot(p[0] - end[0], p[1] - end[1]) < 2) return;
      line.push(p);
      if (before !== null) apply(); // while waiting, the points are kept for the start
    };
    const up = (e: PointerEvent) => {
      fingers.delete(e.pointerId);
      if (waiting !== null) { clearTimeout(waiting); start(); } // a tap paints at once
      if (before !== null && text.current === before) past.current.pop();
      before = null;
      if (fingers.size === 0) crowd = false;
      if (e.pointerType === 'touch') ring(null);
    };
    const leave = () => before === null && ring(null);
    const key = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLTextAreaElement) return;
      if ((e.metaKey || e.ctrlKey) && e.key === 'z') { e.preventDefault(); undo(); return; }
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const picked = tools[Number(e.key) - 1];
      if (picked) setTool(picked.id);
    };
    const quiet = (e: Event) => e.preventDefault();
    canvas.addEventListener('pointerdown', down);
    canvas.addEventListener('pointermove', move);
    canvas.addEventListener('pointerup', up);
    canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('pointerleave', leave);
    canvas.addEventListener('contextmenu', quiet);
    addEventListener('keydown', key);
    return () => {
      if (waiting !== null) clearTimeout(waiting);
      canvas.removeEventListener('pointerdown', down);
      canvas.removeEventListener('pointermove', move);
      canvas.removeEventListener('pointerup', up);
      canvas.removeEventListener('pointercancel', up);
      canvas.removeEventListener('pointerleave', leave);
      canvas.removeEventListener('contextmenu', quiet);
      removeEventListener('keydown', key);
    };
  }, [state, change, undo]);

  useEffect(() => {
    if (state === 'ready' && area.current) area.current.scrollTop = area.current.scrollHeight;
  }, [state]);

  useEffect(() => {
    view.current?.look(tool === 'look' || tool === 'water');
    if (tool === 'look' || tool === 'water') view.current?.cursor(null);
  }, [tool, state]);

  const type = (next: string) => {
    if (Date.now() - typing.current > 800) past.current.push(text.current);
    typing.current = Date.now();
    setFresh(([, , key]) => [0, 0, key]);
    change(next);
  };

  const errors = built?.notes.filter((n) => n.severity === 'error') ?? [];
  const notes = [...errors, ...(built?.notes.filter((n) => n.severity === 'warning') ?? [])];

  return (
    <div className="landing fixed inset-0 flex flex-col overflow-hidden bg-ink font-tight text-white antialiased lg:flex-row">
      <div className="relative min-h-0 flex-1">
        <div ref={host} className="absolute inset-0" style={{ cursor: tool === 'look' ? 'grab' : 'crosshair' }} />

        <header className="pointer-events-none absolute inset-x-0 top-0 flex h-16 items-center gap-4 px-5">
          <Link href="/" className="pointer-events-auto flex items-center gap-2.5 text-xl font-semibold tracking-tight">
            <img src="/brand/via-mark.svg" alt="" className="h-8 w-8" />
            via
          </Link>
          <Link href="/play/tree/" className="pointer-events-auto ml-auto rounded-full border border-white/20 bg-black/40 px-3.5 py-1.5 text-sm text-white/80 backdrop-blur hover:text-white">
            Trees →
          </Link>
          <button type="button" onClick={() => setOpen(!open)} className="pointer-events-auto hidden lg:block rounded-full border border-white/20 bg-black/40 px-3.5 py-1.5 text-sm text-white/80 backdrop-blur hover:text-white">
            {open ? 'Hide text' : 'Show text'}
          </button>
        </header>

        {state !== 'ready' && (
          <p className="absolute inset-0 grid place-items-center px-8 text-center text-sm text-mute" role="status">
            {state === 'loading' ? 'Starting the compiler…' : 'This browser could not start the compiler. It needs WebAssembly and WebGL 2.'}
          </p>
        )}

        {state === 'ready' && (
          <div className="pointer-events-none absolute inset-x-0 bottom-0 flex flex-col items-center gap-3 p-3 sm:p-6">
            <p className={`text-center text-sm text-white/70 transition-opacity ${touched ? 'opacity-0' : ''}`}>{tools.find((t) => t.id === tool)!.hint}{fingers && <><br /><span className="text-white/50">Two fingers move, pinch and turn the view</span></>}</p>
            {shapes(tool) && (
              <div className="pointer-events-auto flex items-center gap-5 rounded-full border border-white/10 bg-black/55 px-5 py-2 text-xs text-white/60 backdrop-blur">
                <label className="flex items-center gap-3">Size<input className="track w-20 sm:w-28" type="range" min={12} max={90} value={size} onChange={(e) => setSize(Number(e.target.value))} /></label>
                <label className="flex items-center gap-3">{tool === 'hill' ? 'Height' : 'Depth'}<input className="track w-20 sm:w-28" type="range" min={4} max={45} value={amount} onChange={(e) => setAmount(Number(e.target.value))} /></label>
              </div>
            )}
            {tool === 'water' && (
              <div className="pointer-events-auto flex items-center gap-5 rounded-full border border-white/10 bg-black/55 px-5 py-2 text-xs text-white/60 backdrop-blur">
                <label className="flex items-center gap-3">
                  Level
                  <input
                    className="track w-44 sm:w-64"
                    type="range"
                    min={0}
                    max={14}
                    step={0.5}
                    value={level(world)}
                    onPointerDown={() => { past.current.push(text.current); setTouched(true); }}
                    onChange={(e) => {
                      const next = withLevel(text.current, Number(e.target.value));
                      const at = next.split('\n').findIndex((l) => /^level\s*=/.test(l));
                      change(next);
                      setFresh(([, , key]) => [at, 1, key + 1]);
                      if (area.current) area.current.scrollTop = Math.max(0, at * LINE - 80);
                    }}
                  />
                  <span className="w-10 tabular-nums text-white/80">{level(world).toFixed(1)} m</span>
                </label>
              </div>
            )}
            <div className="pointer-events-auto flex items-center rounded-2xl sm:gap-1 border border-white/10 bg-black/55 p-1.5 backdrop-blur">
              {tools.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  title={t.hint}
                  aria-pressed={tool === t.id}
                  onClick={() => { setTool(t.id); setTouched(false); }}
                  className={`flex h-13 w-10 flex-col items-center justify-center gap-0.5 rounded-xl text-[11px] transition sm:w-14 ${tool === t.id ? 'bg-white text-black' : 'text-white/65 hover:text-white'}`}
                >
                  <svg viewBox="0 0 22 22" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden><path d={t.icon} /></svg>
                  {t.name}
                </button>
              ))}
              <span className="mx-0.5 h-8 w-px sm:mx-1 bg-white/15" />
              <button type="button" onClick={undo} className="h-13 rounded-xl px-2 text-xs text-white/65 hover:text-white sm:px-3">Undo</button>
              <button type="button" onClick={() => { if (text.current !== first.current) { past.current.push(text.current); change(first.current); setFresh(([, , key]) => [0, 0, key]); } }} className="h-13 rounded-xl px-2 text-xs text-white/65 hover:text-white sm:px-3">Reset</button>
            </div>
          </div>
        )}
      </div>

      {/* The text panel is for wide screens; on a narrow one the valley has the whole screen. */}
      <aside className={`hidden ${open ? 'lg:flex' : ''} h-[30dvh] min-h-0 shrink-0 flex-col border-t border-line bg-[#0c0c0c] lg:h-auto lg:w-[400px] lg:border-l lg:border-t-0`}>
        <div className="flex h-11 shrink-0 items-center gap-3 border-b border-line px-4 text-xs lg:h-16">
          <span className="font-code text-white/80">world.toml</span>
          <span className="ml-auto tabular-nums text-mute" role="status">
            {built?.ok ? `${built.placed.toLocaleString('en')} placed · built in ${Math.round(built.ms)} ms` : built ? 'Not built' : ''}
          </span>
        </div>
        <div className="relative min-h-0 flex-1 overflow-hidden font-code text-xs">
          {fresh[1] > 0 && <div key={fresh[2]} className="fresh pointer-events-none absolute inset-x-0 border-l-2 border-signal" style={{ top: 12 + fresh[0] * LINE - scroll, height: fresh[1] * LINE }} />}
          <textarea
            ref={area}
            aria-label="The world's text. Edit it and the world rebuilds."
            value={world}
            onChange={(e) => type(e.target.value)}
            onScroll={(e) => setScroll(e.currentTarget.scrollTop)}
            spellCheck={false}
            autoCapitalize="off"
            autoCorrect="off"
            wrap="off"
            className="absolute inset-0 h-full w-full resize-none overscroll-none bg-transparent px-4 pb-6 pt-3 text-white/75 outline-none"
            style={{ lineHeight: `${LINE}px` }}
          />
        </div>
        {notes.length > 0 && (
          <ul className="max-h-[38%] shrink-0 overflow-y-auto border-t border-line text-xs leading-relaxed">
            {notes.slice(0, 4).map((n, i) => (
              <li key={i} className="border-b border-line/60 px-4 py-2.5 last:border-0">
                <span className={`font-code ${n.severity === 'error' ? 'text-signal' : 'text-amber-300/80'}`}>{n.code}</span>
                <p className="mt-0.5 text-white/75">{n.message}</p>
                <p className="text-mute">{n.hint}</p>
              </li>
            ))}
          </ul>
        )}
        <p className="hidden shrink-0 border-t border-line px-4 py-3 text-xs text-mute lg:block">
          The real compiler, running in this page. Edit the text and the world rebuilds.{' '}
          <Link className="text-white/70 hover:text-white" href="/docs/">Docs →</Link>
        </p>
      </aside>
    </div>
  );
}
