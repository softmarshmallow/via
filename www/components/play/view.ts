import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { bytesOf, type Built, type Files } from './via';
import type { P } from './strokes';

// Draws what the compiler returned: the height field, the ground's materials and the placed models.
// via is x east, y north, z up; three.js is x east, y up, z south.

const SIDE = 225; // posts a side
const DEEP = -5.5;
// The starter pack's own colours (lib/packs/starter.toml), as a share of each material at a post.
const PAINT: Record<string, [number, number, number]> = {
  grass: [0.15, 0.27, 0.07], meadow: [0.3, 0.37, 0.11], sand: [0.72, 0.6, 0.38], rock: [0.34, 0.31, 0.28], earth: [0.33, 0.22, 0.12],
};
const SKY = 0x0a0f12;

type Model = { geometry: THREE.BufferGeometry; material: THREE.Material }[];
type Thing = { asset: string; x: number; y: number; z: number; turn: number; size: number; shown: number; goal: number; height: number; wait: number };

export class View {
  readonly canvas: HTMLCanvasElement;
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(36, 1, 1, 3000);
  readonly orbit: OrbitControls;
  private land: THREE.Mesh<THREE.BufferGeometry>;
  private now = new Float32Array(SIDE * SIDE).fill(DEEP);
  private goal = new Float32Array(SIDE * SIDE).fill(DEEP);
  private depths = new Uint16Array(SIDE * SIDE);
  private depthMap: THREE.DataTexture;
  private clock = { value: 0 };
  private ring: THREE.LineLoop<THREE.BufferGeometry, THREE.LineBasicMaterial>;
  private models = new Map<string, Model>();
  private things = new Map<string, Thing>();
  private batches = new Map<string, THREE.InstancedMesh[]>();
  private settling = true;
  private moving = false;
  private frame = 0;
  private last = 0;
  private still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private watcher: ResizeObserver;

  constructor(private host: HTMLElement) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.canvas = this.renderer.domElement;
    this.canvas.style.cssText = 'display:block;width:100%;height:100%;touch-action:none;outline:none';
    host.append(this.canvas);
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.shadowMap.autoUpdate = false;

    this.scene.background = new THREE.Color(SKY);
    this.scene.fog = new THREE.Fog(SKY, 330, 900);
    this.scene.add(new THREE.HemisphereLight(0xa9c4dd, 0x3b3426, 1.1));
    const sun = new THREE.DirectionalLight(0xffd2a0, 3.6);
    sun.position.set(-150, 105, 70);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -135, right: 135, top: 135, bottom: -135, near: 10, far: 420 });
    sun.shadow.normalBias = 0.5;
    sun.shadow.bias = -0.0004;
    this.scene.add(sun);

    this.land = this.makeLand();
    this.depthMap = new THREE.DataTexture(this.depths, SIDE, SIDE, THREE.RedFormat, THREE.HalfFloatType);
    this.depthMap.magFilter = this.depthMap.minFilter = THREE.LinearFilter;
    this.scene.add(this.land, this.makeSeabed(), this.makeSea());

    this.ring = new THREE.LineLoop(
      new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(72 * 3), 3)),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.9, depthTest: false, fog: false, toneMapped: false }),
    );
    this.ring.frustumCulled = false;
    this.ring.renderOrder = 5;
    this.ring.visible = false;
    this.scene.add(this.ring);

    this.orbit = new OrbitControls(this.camera, this.canvas);
    Object.assign(this.orbit, { enableDamping: true, dampingFactor: 0.1, minDistance: 60, maxDistance: 460, maxPolarAngle: 1.42, enablePan: false });
    this.orbit.target.set(0, 0, host.clientHeight > host.clientWidth ? 14 : 8);
    this.orbit.addEventListener('change', () => (this.moving = true));
    this.look(false);

    this.watcher = new ResizeObserver(() => this.fit());
    this.watcher.observe(host);
    this.fit();
    const tall = host.clientHeight > host.clientWidth;
    this.camera.position.set(90, tall ? 150 : 92, 190).setLength(tall ? 400 : 258);
    this.orbit.update();
    this.frame = requestAnimationFrame(this.tick);
  }

  /** With `free`, one finger or the main button turns the camera; otherwise they paint. */
  look(free: boolean) {
    this.orbit.mouseButtons = { LEFT: free ? THREE.MOUSE.ROTATE : null, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.ROTATE };
    this.orbit.touches = { ONE: free ? THREE.TOUCH.ROTATE : null, TWO: THREE.TOUCH.DOLLY_ROTATE };
  }

  async load(files: Files) {
    const loader = new GLTFLoader();
    await Promise.all(
      Object.entries(files).filter(([path]) => path.endsWith('.glb')).map(async ([path, file]) => {
        const bytes = bytesOf(file);
        const { scene } = await loader.parseAsync(bytes.buffer as ArrayBuffer, '');
        const parts: Model = [];
        scene.updateMatrixWorld(true);
        scene.traverse((o) => {
          if (o instanceof THREE.Mesh) parts.push({ geometry: o.geometry.clone().applyMatrix4(o.matrixWorld), material: o.material });
        });
        this.models.set(path.split('/').pop()!.slice(0, -4), parts);
      }),
    );
  }

  show(built: Built) {
    const at = built.fields.height;
    if (!built.ok || !at || at[1] !== SIDE * SIDE) return;
    this.goal = built.floats.slice(at[0], at[0] + at[1]);
    this.paint(built);
    const first = this.things.size === 0;
    const kept = new Set<string>();
    for (const [name, asset, x, y, z, bearing, size] of built.instances) {
      kept.add(name);
      const old = this.things.get(name);
      const same = old?.asset === asset && Math.hypot(old.x - x, old.y - y) < 30;
      // Trees arrive from the west, the first time.
      const thing: Thing = same ? old : { asset, x, y, z, turn: 0, size, shown: 0, goal: 1, height: z, wait: first ? 0.15 + x / 320 : 0 };
      Object.assign(thing, { x, y, height: z, turn: Math.PI - (bearing * Math.PI) / 180, size, goal: 1 });
      this.things.set(name, thing);
    }
    for (const [name, thing] of this.things) if (!kept.has(name)) thing.goal = 0;
    if (this.still) this.settle();
    this.settling = true;
  }

  private settle() {
    this.now.set(this.goal);
    for (const [name, t] of this.things) {
      if (!t.goal) this.things.delete(name);
      t.shown = t.goal;
      t.z = t.height;
      t.wait = 0;
    }
  }

  private paint(built: Built) {
    const colour = this.land.geometry.getAttribute('color') as THREE.BufferAttribute;
    const out = colour.array as Float32Array;
    out.fill(0);
    for (const [name, rgb] of Object.entries(PAINT)) {
      const at = built.fields[`ground.${name}`];
      if (!at) continue;
      for (let i = 0; i < SIDE * SIDE; i++) {
        const w = built.floats[at[0] + i];
        if (w) { out[i * 3] += w * rgb[0]; out[i * 3 + 1] += w * rgb[1]; out[i * 3 + 2] += w * rgb[2]; }
      }
    }
    colour.needsUpdate = true;
  }

  private makeLand() {
    const geometry = new THREE.PlaneGeometry(SIDE - 1, SIDE - 1, SIDE - 1, SIDE - 1).rotateX(-Math.PI / 2);
    // Rows from the south, as via writes them.
    const p = geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let j = 0; j < SIDE; j++) for (let i = 0; i < SIDE; i++) p.setXYZ(j * SIDE + i, i - 112, DEEP, 112 - j);
    const index: number[] = [];
    for (let j = 0; j < SIDE - 1; j++) for (let i = 0; i < SIDE - 1; i++) {
      const a = j * SIDE + i, b = a + 1, c = a + SIDE, d = c + 1;
      index.push(a, b, d, a, d, c);
    }
    geometry.setIndex(index);
    geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(SIDE * SIDE * 3).fill(0.4), 3));
    geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 200);
    const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 });
    material.onBeforeCompile = (s) => {
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = position;');
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>
varying vec3 vAt;
float h2(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
float grain = n2(vAt.xz * 1.7) * .5 + n2(vAt.xz * 5.) * .3 + n2(vAt.xz * .25) * .5;
diffuseColor.rgb *= .72 + grain * .43;
diffuseColor.rgb *= mix(1., .55, smoothstep(.5, -.4, vAt.y));`);
    };
    const mesh = new THREE.Mesh(geometry, material);
    mesh.castShadow = mesh.receiveShadow = true;
    return mesh;
  }

  private makeSeabed() {
    const bed = new THREE.Mesh(new THREE.RingGeometry(100, 1600, 4, 1, Math.PI / 4), new THREE.MeshStandardMaterial({ color: 0x2a3a34, roughness: 1 }));
    bed.rotation.x = -Math.PI / 2;
    bed.position.y = DEEP - 0.4;
    return bed;
  }

  private makeSea() {
    const material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.28, metalness: 0, transparent: true, depthWrite: false });
    material.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, { uLand: { value: this.depthMap }, uTime: this.clock });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec2 vAt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = position.xz;');
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>
varying vec2 vAt;
uniform sampler2D uLand;
uniform float uTime;
vec2 slopeOf(vec2 p) {
  vec2 g = vec2(0.);
  g += vec2(.8, .6) * cos(dot(p, vec2(.8, .6)) * .55 + uTime * 1.1);
  g += vec2(-.5, .87) * cos(dot(p, vec2(-.5, .87)) * .83 + uTime * 1.4);
  g += vec2(.2, -.98) * cos(dot(p, vec2(.2, -.98)) * 1.7 + uTime * 2.1) * .6;
  return g;
}`)
        .replace('#include <color_fragment>', `#include <color_fragment>
vec2 uv2 = (vec2(vAt.x, -vAt.y) + 112.5) / 225.;
float deep = -texture2D(uLand, clamp(uv2, .003, .997)).r;
float far = smoothstep(105., 135., max(abs(vAt.x), abs(vAt.y)));
deep = mix(deep, 5.5, far);
deep = mix(deep, 5.5, smoothstep(4.2, 5.2, deep));
vec3 shallow = vec3(.11, .36, .36), open = vec3(.012, .05, .07);
diffuseColor.rgb = mix(shallow, open, smoothstep(.2, 5.2, deep));
float wash = sin(deep * 5.5 - uTime * 1.3 + sin(vAt.x * .21) + cos(vAt.y * .17)) * .5 + .5;
float foam = smoothstep(.42, .05, deep) * .55 + smoothstep(1.3, .2, deep) * smoothstep(.82, 1., wash) * .35;
diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.85, .92, .9), foam);
diffuseColor.a = clamp(.35 + deep * .17 + foam * .4, 0., 1.) * smoothstep(-.02, .05, deep);`)
        .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
vec2 tilt = slopeOf(vAt) * .045;
normal = normalize((viewMatrix * vec4(-tilt.x, 1., -tilt.y, 0.)).xyz);`);
    };
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(2400, 2400).rotateX(-Math.PI / 2), material);
    return sea;
  }

  private heightAt(x: number, y: number) {
    const u = Math.min(SIDE - 1.001, Math.max(0, x)), v = Math.min(SIDE - 1.001, Math.max(0, y));
    const i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, k = j * SIDE + i, h = this.now;
    return (h[k] * (1 - a) + h[k + 1] * a) * (1 - b) + (h[k + SIDE] * (1 - a) + h[k + SIDE + 1] * a) * b;
  }

  /** Where the pointer meets the land or the sea, in via's metres. */
  pick(clientX: number, clientY: number): P | null {
    const box = this.canvas.getBoundingClientRect();
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2(((clientX - box.left) / box.width) * 2 - 1, 1 - ((clientY - box.top) / box.height) * 2), this.camera);
    const { origin: o, direction: d } = ray.ray;
    if (d.y >= -0.001) return null;
    const top = Math.max(0, (o.y - 70) / -d.y), end = o.y / -d.y;
    const gap = (t: number) => o.y + d.y * t - Math.max(0, this.heightAt(o.x + d.x * t + 112, 112 - o.z - d.z * t));
    let near = top;
    for (let t = top; t <= end + 1; t += 0.8) {
      if (gap(t) <= 0) {
        let far = t;
        for (let i = 0; i < 12; i++) { const mid = (near + far) / 2; if (gap(mid) > 0) near = mid; else far = mid; }
        const x = o.x + d.x * far + 112, y = 112 - o.z - d.z * far;
        return x < 0 || y < 0 || x > 224 || y > 224 ? null : [x, y];
      }
      near = t;
    }
    return null;
  }

  private brush: { at: P; size: number } | null = null;
  cursor(at: P | null, size = 0, colour = 0xffffff) {
    this.brush = at && { at, size };
    this.ring.material.color.setHex(colour);
    this.moving = true;
  }

  private drawRing() {
    this.ring.visible = !!this.brush;
    if (!this.brush) return;
    const p = this.ring.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const a = (i / p.count) * Math.PI * 2;
      const x = this.brush.at[0] + Math.cos(a) * this.brush.size, y = this.brush.at[1] + Math.sin(a) * this.brush.size;
      p.setXYZ(i, x - 112, Math.max(0, this.heightAt(x, y)) + 0.35, 112 - y);
    }
    p.needsUpdate = true;
  }

  private drape() {
    const p = this.land.geometry.getAttribute('position') as THREE.BufferAttribute;
    const q = this.land.geometry.getAttribute('normal') as THREE.BufferAttribute;
    const h = this.now, pa = p.array as Float32Array, na = q.array as Float32Array;
    for (let j = 0, k = 0; j < SIDE; j++) for (let i = 0; i < SIDE; i++, k++) {
      pa[k * 3 + 1] = h[k];
      const w = i ? k - 1 : k, e = i < SIDE - 1 ? k + 1 : k, s = j ? k - SIDE : k, n = j < SIDE - 1 ? k + SIDE : k;
      const nx = (h[w] - h[e]) / (e - w || 1), nz = (h[n] - h[s]) / ((n - s) / SIDE || 1), l = 1 / Math.hypot(nx, 1, nz);
      na[k * 3] = nx * l; na[k * 3 + 1] = l; na[k * 3 + 2] = nz * l;
      this.depths[k] = THREE.DataUtils.toHalfFloat(h[k]);
    }
    p.needsUpdate = q.needsUpdate = this.depthMap.needsUpdate = true;
  }

  private place() {
    const groups = new Map<string, Thing[]>();
    for (const t of this.things.values()) (groups.get(t.asset) ?? groups.set(t.asset, []).get(t.asset)!).push(t);
    for (const [asset, meshes] of this.batches) if (!groups.has(asset)) for (const m of meshes) m.count = 0;
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), at = new THREE.Vector3(), s = new THREE.Vector3();
    for (const [asset, list] of groups) {
      let meshes = this.batches.get(asset);
      if (!meshes || meshes[0]?.instanceMatrix.count < list.length) {
        for (const old of meshes ?? []) { this.scene.remove(old); old.dispose(); }
        meshes = (this.models.get(asset) ?? []).map(({ geometry, material }) => {
          const mesh = new THREE.InstancedMesh(geometry, material, Math.ceil(list.length * 1.5) + 8);
          mesh.castShadow = mesh.receiveShadow = true;
          mesh.frustumCulled = false;
          this.scene.add(mesh);
          return mesh;
        });
        this.batches.set(asset, meshes);
      }
      list.forEach((t, i) => {
        const grow = t.shown * t.shown * (3 - 2 * t.shown);
        m.compose(at.set(t.x - 112, t.z, 112 - t.y), q.setFromAxisAngle(up, t.turn), s.setScalar(Math.max(1e-4, t.size * grow)));
        for (const mesh of meshes!) mesh.setMatrixAt(i, m);
      });
      for (const mesh of meshes) { mesh.count = list.length; mesh.instanceMatrix.needsUpdate = true; }
    }
  }

  private tick = (time: number) => {
    this.frame = requestAnimationFrame(this.tick);
    const dt = Math.min(0.05, (time - this.last) / 1000 || 0);
    this.last = time;
    this.orbit.update();
    if (this.settling) {
      const k = 1 - Math.exp(-dt * 14);
      let left = 0;
      for (let i = 0; i < this.now.length; i++) {
        const d = this.goal[i] - this.now[i];
        this.now[i] += d * k;
        if (d > left || -d > left) left = Math.abs(d);
      }
      let busy = left > 0.004;
      for (const [name, t] of this.things) {
        t.z += (t.height - t.z) * k;
        if (t.wait > 0) { t.wait -= dt; busy = true; continue; }
        if (t.shown !== t.goal) {
          busy = true;
          t.shown = t.goal ? Math.min(1, t.shown + dt * 3.2) : Math.max(0, t.shown - dt * 5);
          if (!t.shown && !t.goal) this.things.delete(name);
        }
      }
      if (!busy) { this.settle(); this.settling = false; }
      this.drape();
      this.place();
      this.renderer.shadowMap.needsUpdate = true;
    }
    if (!this.still) this.clock.value = time / 1000;
    else if (!this.settling && !this.moving) return;
    if (this.settling || this.moving) this.drawRing();
    this.moving = false;
    this.renderer.render(this.scene, this.camera);
  };

  private fit() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.moving = true;
  }

  dispose() {
    cancelAnimationFrame(this.frame);
    this.watcher.disconnect();
    this.orbit.dispose();
    this.renderer.dispose();
    this.canvas.remove();
  }
}
