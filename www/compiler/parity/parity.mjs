import fs from 'node:fs';import path from 'node:path';
const [W,SRC,LIST,OUT]=process.argv.slice(2);const mod=new WebAssembly.Module(fs.readFileSync(W));const enc=new TextEncoder,dec=new TextDecoder;let e;
const give=b=>{const p=e.via_alloc(b.length);new Uint8Array(e.memory.buffer).set(b,p);return[p,b.length]};
const all=[];const walk=d=>{for(const f of fs.readdirSync(d,{withFileTypes:true})){const a=path.join(d,f.name);if(f.isDirectory())walk(a);else if(f.isFile())all.push([a,fs.readFileSync(a)])}};
for(const d of ['lib','spec/cases','examples','fixtures'])walk(path.join(SRC,d));
const start=()=>{e=new WebAssembly.Instance(mod,{}).exports;for(const[a,b]of all)e.via_put(...give(enc.encode(a)),...give(b))};start();
let stops=0;const out=fs.openSync(OUT,'w');
for(const w of fs.readFileSync(LIST,'utf8').trim().split('\n')){const t=performance.now();let r;try{const q=e.via_digest(...give(enc.encode(w)),...give(enc.encode(path.join(SRC,'lib'))));const n=new DataView(e.memory.buffer).getUint32(q,true);r=dec.decode(new Uint8Array(e.memory.buffer,q+4,n));e.via_free(q,n+4)}catch(x){r='STOPPED '+x.message;stops++;start()}
fs.writeSync(out,`${w}\t${r}\t${(performance.now()-t).toFixed(0)}\n`)}
console.log('stops',stops,'peak memory MB',(e.memory.buffer.byteLength/1e6).toFixed(0));
