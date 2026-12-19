// The files the compiler reads, kept in memory, behind the standard sandbox calls (WASI preview 1).
// via's compiler is built unchanged; where it would open a file on disk, it asks here. Read-only:
// the build the page asks for writes nothing.

const OK = 0, BADF = 8, INVAL = 28, ISDIR = 31, NOENT = 44, NOSYS = 52, NOTDIR = 54, ROFS = 69;
const DIRECTORY = 3, REGULAR = 4;
const ROOT = 3; // the one folder the compiler is given: "/"

type Open = { path: string; dir: boolean; data: Uint8Array | null; at: number };

export class Exit extends Error {
  code: number;
  constructor(code: number) {
    super(`exit ${code}`);
    this.code = code;
  }
}

const encoder = new TextEncoder();
const decoder = new TextDecoder();

function clean(path: string): string {
  const out: string[] = [];
  for (const part of path.split('/')) {
    if (part === '' || part === '.') continue;
    if (part === '..') out.pop();
    else out.push(part);
  }
  return `/${out.join('/')}`;
}

export class MemoryFiles {
  private files = new Map<string, Uint8Array>();
  private dirs = new Set<string>(['/']);
  private open = new Map<number, Open>([[ROOT, { path: '/', dir: true, data: null, at: 0 }]]);
  private next = ROOT + 1;
  private memory!: WebAssembly.Memory;
  /** What the compiler wrote to its error stream since the last `takeErr()`: a panic's message. */
  private err = '';

  put(path: string, data: Uint8Array) {
    path = clean(path);
    this.files.set(path, data);
    for (let i = path.lastIndexOf('/'); i > 0; i = path.lastIndexOf('/', i - 1)) this.dirs.add(path.slice(0, i));
  }

  attach(memory: WebAssembly.Memory) {
    this.memory = memory;
    this.open = new Map([[ROOT, { path: '/', dir: true, data: null, at: 0 }]]);
    this.next = ROOT + 1;
  }

  takeErr(): string {
    const text = this.err;
    this.err = '';
    return text;
  }

  private view() {
    return new DataView(this.memory.buffer);
  }
  private bytes(at: number, length: number) {
    return new Uint8Array(this.memory.buffer, at, length);
  }
  private pathAt(dir: number, at: number, length: number): string | null {
    const from = this.open.get(dir);
    if (!from?.dir) return null;
    return clean(`${from.path}/${decoder.decode(this.bytes(at, length))}`);
  }
  private stat(out: number, dir: boolean, size: number) {
    const v = this.view();
    for (let i = 0; i < 64; i += 8) v.setBigUint64(out + i, 0n, true);
    v.setUint8(out + 16, dir ? DIRECTORY : REGULAR);
    v.setBigUint64(out + 24, 1n, true);
    v.setBigUint64(out + 32, BigInt(size), true);
  }
  private children(path: string): [string, boolean][] {
    const prefix = path === '/' ? '/' : `${path}/`;
    const found = new Map<string, boolean>();
    const take = (p: string, dir: boolean) => {
      if (p.length > prefix.length && p.startsWith(prefix) && !p.slice(prefix.length).includes('/')) found.set(p.slice(prefix.length), dir);
    };
    for (const d of this.dirs) take(d, true);
    for (const f of this.files.keys()) take(f, false);
    return [...found].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0));
  }

  imports(): WebAssembly.Imports {
    const known: Record<string, (...a: never[]) => number | void> = {
      environ_sizes_get: (count: number, size: number) => {
        this.view().setUint32(count, 0, true);
        this.view().setUint32(size, 0, true);
        return OK;
      },
      environ_get: () => OK,
      args_sizes_get: (count: number, size: number) => {
        this.view().setUint32(count, 0, true);
        this.view().setUint32(size, 0, true);
        return OK;
      },
      args_get: () => OK,
      clock_time_get: (_id: number, _precision: bigint, out: number) => {
        this.view().setBigUint64(out, BigInt(Math.round(performance.now() * 1e6)), true);
        return OK;
      },
      random_get: (at: number, length: number) => {
        // Seeds for the standard library's hash tables. The build does not depend on them.
        for (let i = 0; i < length; i += 65536) crypto.getRandomValues(this.bytes(at + i, Math.min(65536, length - i)));
        return OK;
      },
      fd_prestat_get: (fd: number, out: number) => {
        if (fd !== ROOT) return BADF;
        this.view().setUint32(out, 0, true);
        this.view().setUint32(out + 4, 1, true);
        return OK;
      },
      fd_prestat_dir_name: (fd: number, at: number, length: number) => {
        if (fd !== ROOT) return BADF;
        this.bytes(at, length).set(encoder.encode('/').subarray(0, length));
        return OK;
      },
      fd_fdstat_get: (fd: number, out: number) => {
        const f = this.open.get(fd);
        const v = this.view();
        for (let i = 0; i < 24; i += 8) v.setBigUint64(out + i, 0n, true);
        v.setUint8(out, fd < ROOT ? 2 : f?.dir ? DIRECTORY : REGULAR);
        v.setBigUint64(out + 8, 0xffff_ffff_ffff_ffffn, true);
        v.setBigUint64(out + 16, 0xffff_ffff_ffff_ffffn, true);
        return fd < ROOT || f ? OK : BADF;
      },
      path_open: (dir: number, _look: number, at: number, length: number, oflags: number, _r: bigint, _i: bigint, _f: number, out: number) => {
        const path = this.pathAt(dir, at, length);
        if (path === null) return BADF;
        const data = this.files.get(path);
        const isDir = this.dirs.has(path);
        if (!data && !isDir) return oflags & 1 ? ROFS : NOENT;
        if (oflags & 2 && !isDir) return NOTDIR;
        const fd = this.next++;
        this.open.set(fd, { path, dir: isDir, data: data ?? null, at: 0 });
        this.view().setUint32(out, fd, true);
        return OK;
      },
      path_filestat_get: (dir: number, _look: number, at: number, length: number, out: number) => {
        const path = this.pathAt(dir, at, length);
        if (path === null) return BADF;
        const data = this.files.get(path);
        if (!data && !this.dirs.has(path)) return NOENT;
        this.stat(out, !data, data?.length ?? 0);
        return OK;
      },
      fd_filestat_get: (fd: number, out: number) => {
        const f = this.open.get(fd);
        if (!f) return BADF;
        this.stat(out, f.dir, f.data?.length ?? 0);
        return OK;
      },
      fd_read: (fd: number, iovs: number, count: number, out: number) => {
        const f = this.open.get(fd);
        if (!f) return BADF;
        if (!f.data) return ISDIR;
        let total = 0;
        for (let i = 0; i < count; i++) {
          const to = this.view().getUint32(iovs + i * 8, true);
          const room = this.view().getUint32(iovs + i * 8 + 4, true);
          const part = f.data.subarray(f.at, f.at + room);
          this.bytes(to, part.length).set(part);
          f.at += part.length;
          total += part.length;
          if (part.length < room) break;
        }
        this.view().setUint32(out, total, true);
        return OK;
      },
      fd_seek: (fd: number, offset: bigint, whence: number, out: number) => {
        const f = this.open.get(fd);
        if (!f?.data) return BADF;
        const base = whence === 0 ? 0 : whence === 1 ? f.at : f.data.length;
        const to = base + Number(offset);
        if (to < 0) return INVAL;
        f.at = to;
        this.view().setBigUint64(out, BigInt(to), true);
        return OK;
      },
      fd_readdir: (fd: number, at: number, room: number, cookie: bigint, out: number) => {
        const f = this.open.get(fd);
        if (!f?.dir) return BADF;
        const list = this.children(f.path);
        const buffer = new Uint8Array(room);
        const v = new DataView(buffer.buffer);
        let used = 0;
        for (let i = Number(cookie); i < list.length && used < room; i++) {
          const [name, dir] = list[i];
          const text = encoder.encode(name);
          const entry = new Uint8Array(24 + text.length);
          const e = new DataView(entry.buffer);
          e.setBigUint64(0, BigInt(i + 1), true);
          e.setBigUint64(8, BigInt(i + 1), true);
          e.setUint32(16, text.length, true);
          e.setUint8(20, dir ? DIRECTORY : REGULAR);
          entry.set(text, 24);
          const part = entry.subarray(0, room - used);
          buffer.set(part, used);
          used += part.length;
        }
        void v;
        this.bytes(at, used).set(buffer.subarray(0, used));
        this.view().setUint32(out, used, true);
        return OK;
      },
      fd_write: (fd: number, iovs: number, count: number, out: number) => {
        let total = 0;
        for (let i = 0; i < count; i++) {
          const from = this.view().getUint32(iovs + i * 8, true);
          const length = this.view().getUint32(iovs + i * 8 + 4, true);
          if (fd === 2) this.err += decoder.decode(this.bytes(from, length).slice());
          total += length;
        }
        this.view().setUint32(out, total, true);
        return fd === 1 || fd === 2 ? OK : ROFS;
      },
      fd_close: (fd: number) => (this.open.delete(fd) ? OK : BADF),
      proc_exit: (code: number) => {
        throw new Exit(code);
      },
    };
    // Anything else the compiler might ask for is answered "not supported" instead of failing to load.
    const all = new Proxy(known, { get: (o, name: string) => o[name] ?? (() => NOSYS), has: () => true });
    return { wasi_snapshot_preview1: all as unknown as WebAssembly.ModuleImports };
  }
}
