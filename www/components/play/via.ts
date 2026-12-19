// Runs via's compiler (public/play/via.wasm). Used by the worker, and by compiler/check.mjs.
import { MemoryFiles } from './wasi.ts';

export type Note = { severity: 'error' | 'warning'; code: string; subject: string; message: string; hint: string; at: [number, number] | null };
/** name, asset, x east, y north, z up, bearing in degrees, scale */
export type Placed = [string, string, number, number, number, number, number];
export type Built = {
  ok: boolean;
  ms: number;
  grid: { nx: number; ny: number; x: number; y: number; r: number } | null;
  fields: Record<string, [offset: number, length: number]>;
  floats: Float32Array<ArrayBuffer>;
  instances: Placed[];
  notes: Note[];
};
export type Files = Record<string, string | { b64: string }>;

type Door = {
  memory: WebAssembly.Memory;
  via_alloc(n: number): number;
  via_free(p: number, n: number): void;
  via_build(w: number, wn: number, l: number, ln: number): number;
};

const encoder = new TextEncoder();
const decoder = new TextDecoder();

export function bytesOf(file: string | { b64: string }): Uint8Array {
  return typeof file === 'string' ? encoder.encode(file) : Uint8Array.from(atob(file.b64), (c) => c.charCodeAt(0));
}

export class Via {
  private door!: Door;
  private module: WebAssembly.Module;
  /** The files the compiler reads. They stay on this side; the compiler asks for them as it would a disk. */
  private files = new MemoryFiles();
  constructor(module: WebAssembly.Module, files: Files) {
    this.module = module;
    for (const [path, file] of Object.entries(files)) this.files.put(path, bytesOf(file));
    this.start();
  }

  private start() {
    this.door = new WebAssembly.Instance(this.module, this.files.imports()).exports as unknown as Door;
    this.files.attach(this.door.memory);
  }

  private give(bytes: Uint8Array): [number, number] {
    const p = this.door.via_alloc(bytes.length);
    new Uint8Array(this.door.memory.buffer).set(bytes, p);
    return [p, bytes.length];
  }

  build(world: string): Built {
    const t = performance.now();
    try {
      this.files.put('/valley/world.toml', encoder.encode(world));
      const p = this.door.via_build(...this.give(encoder.encode('/valley/world.toml')), ...this.give(encoder.encode('/lib')));
      const memory = this.door.memory.buffer;
      const view = new DataView(memory);
      const total = view.getUint32(p, true);
      const textLength = view.getUint32(p + 4, true);
      const head = JSON.parse(decoder.decode(new Uint8Array(memory, p + 8, textLength)));
      const floats = new Float32Array(memory.slice(p + 8 + textLength, p + 4 + total));
      this.door.via_free(p, total + 4);
      return { grid: null, fields: {}, instances: [], ...head, floats, ms: performance.now() - t };
    } catch (e) {
      // A trap leaves the module's memory in an unknown state: start a clean one and say so.
      const said = this.files.takeErr().trim().split('\n')[0];
      this.start();
      const note: Note = { severity: 'error', code: 'page.stopped', subject: 'world', message: `The compiler stopped: ${said || (e as Error).message}`, hint: '', at: null };
      return { ok: false, ms: performance.now() - t, grid: null, fields: {}, floats: new Float32Array(), instances: [], notes: [note] };
    }
  }
}
