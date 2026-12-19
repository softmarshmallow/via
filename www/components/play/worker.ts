import { Via, type Files } from './via';

// The compiler runs here, off the page's thread, so painting stays smooth while it works.
let via: Via;
const reply = (message: unknown, transfer: Transferable[] = []) => (self as unknown as Worker).postMessage(message, transfer);

self.onmessage = async ({ data }: MessageEvent<{ start?: { module: WebAssembly.Module; files: Files }; id?: number; world?: string }>) => {
  if (data.start) via = new Via(data.start.module, data.start.files);
  if (data.world !== undefined) {
    const built = via.build(data.world);
    reply({ id: data.id, built }, [built.floats.buffer]);
  }
};
