// Runs via's tree generator (lib/vegetation, plain Python, unchanged) off the page's thread.
// The Python runtime is Pyodide: CPython built for the browser. It is fetched when this starts.
// A plain module, copied to public/play/ as it is: Pyodide needs a module worker, and the site's
// bundler makes classic ones.
import { loadPyodide } from './py/pyodide.mjs';

let python;
let grow;

async function start(files) {
  python = await loadPyodide({ indexURL: new URL('./py/', import.meta.url).href });
  for (const [path, file] of Object.entries(files)) {
    python.FS.mkdirTree(path.slice(0, path.lastIndexOf('/')));
    python.FS.writeFile(path, typeof file === 'string' ? file : Uint8Array.from(atob(file.b64), (c) => c.charCodeAt(0)));
  }
  python.runPython(`
import sys
sys.path.insert(0, '/via')
from lib.vegetation.growth.broadleaf import broadleaf
from lib.vegetation.appearance import broadleaf_model

def grow(seed, height, look):
    broadleaf_model(broadleaf(seed=seed, height=height), seed=seed, look=look).write('/tree.glb')
`);
  grow = python.globals.get('grow');
}

self.onmessage = async ({ data }) => {
  try {
    if (data.start) {
      await start(data.start);
      self.postMessage({ ready: true });
    }
    if (data.id !== undefined && grow) {
      const t = performance.now();
      grow(data.seed, data.height, data.look);
      const glb = python.FS.readFile('/tree.glb').slice();
      self.postMessage({ id: data.id, glb, ms: performance.now() - t }, [glb.buffer]);
    }
  } catch (e) {
    self.postMessage({ id: data.id, failed: String(e?.message ?? e).trim().split('\n').pop() });
  }
};
