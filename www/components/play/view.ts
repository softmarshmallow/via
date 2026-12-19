import * as THREE from 'three/webgpu';
import { abs, cameraPosition, clamp, cos, cross, distance, dot, float, floor, fract, hash, instanceIndex, ivec2, length, materialColor, max, min, mix, normalViewGeometry, normalWorldGeometry, normalize, positionGeometry, positionLocal, positionView, positionWorld, pow, select, sign, sin, smoothstep, step, texture, textureLoad, transformNormalToView, uniform, vec2, vec3, vec4, vertexColor } from 'three/tsl';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { quarterView, twoFingers, type Ground } from './touch';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MIST, SKY_LIGHT, SUN, SUN_COLOUR, SUN_POWER, fall, fbm2, film, n2, open, rgb, sky, trackpad, tuft, xyz, type V } from './look';
import { bytesOf, type Built, type Files } from './via';
import type { P } from './strokes';

// Draws what the compiler returned: the height field, the ground's materials, the water and the
// placed models. Nothing here decides where anything is. via is x east, y north, z up; three.js is
// x east, y up, z south.
//
// The light, the air and the water follow the film on the home page (examples/showreel/short/
// landscape.py): the same sun, sky gradient, mist and depth-coloured water, in linear colour.

const WAY_REACH = 16; // metres: past this a road is not near

export type Quality = 'high' | 'medium' | 'low';
const LEVELS: Record<Quality, { pixels: number; samples: number; shadow: number; ao: boolean; bloom: boolean; near: number; mid: number; tufts: number; span: number }> = {
  high: { pixels: 2, samples: 4, shadow: 4096, ao: true, bloom: true, near: 170, mid: 460, tufts: 110_000, span: 150 },
  medium: { pixels: 1.5, samples: 4, shadow: 2048, ao: false, bloom: true, near: 110, mid: 340, tufts: 42_000, span: 110 },
  low: { pixels: 1, samples: 0, shadow: 1024, ao: false, bloom: false, near: 60, mid: 220, tufts: 0, span: 0 },
};

type Part = { geometry: THREE.BufferGeometry; material: THREE.Material };
type Model = { lods: Part[][]; rigid: boolean; tall: number };
type Thing = { asset: string; x: number; y: number; z: number; turn: number; size: number; height: number };
type Grid = { nx: number; ny: number; x: number; y: number; r: number };

/** Water lit by the sun as a scatter of glints off the waves that face it, not as one white sheet. */
class Glinting extends THREE.PhysicalLightingModel {
  constructor(private glint: V) {
    super();
  }
  indirect(builder: V) {
    const lit = builder.context.reflectedLight;
    lit.directSpecular.assign(min(lit.directSpecular.mul(this.glint.mul(0.5).add(0.05)), vec3(5)));
    super.indirect(builder);
  }
}

export class View {
  readonly canvas: HTMLCanvasElement;
  readonly orbit: OrbitControls;
  private renderer: THREE.WebGPURenderer;
  private pipeline: THREE.RenderPipeline | null = null;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(38.5, 1, 1.5, 9000);
  private sun = new THREE.DirectionalLight(SUN_COLOUR, SUN_POWER);
  private sky: THREE.Mesh;
  private quality: Quality;
  private level = LEVELS.high;

  private grid: Grid | null = null;
  private land: THREE.Mesh | null = null;
  private sea: THREE.Mesh | null = null;
  private now = new Float32Array(0);
  private goal = new Float32Array(0);
  private halves = new Uint16Array(0);
  private heightMap: THREE.DataTexture | null = null;
  private weights: THREE.DataTexture[] = [];
  private marks: THREE.DataTexture | null = null;
  private grass: THREE.Mesh | null = null;
  private paints = new Map<string, [number, number, number]>();
  // What the shaders are told each frame.
  private u = {
    time: uniform(0),
    level: uniform(0), // the water's height
    grid: uniform(new THREE.Vector4(0, 0, 1, 1)), // from metres to a place in the grid's textures
    posts: uniform(new THREE.Vector4(0, 0, 1, 2)), // the grid's corner, posts per metre
    cells: uniform(new THREE.Vector2(2, 2)), // posts across and along
    focus: uniform(new THREE.Vector3()), // where the square of grass sits
    span: uniform(1), // and how wide it is
    colours: Array.from({ length: 8 }, () => uniform(new THREE.Vector3())), // the ground materials' colours
  };
  private waterGoal = 0;

  private ring: THREE.Line<THREE.BufferGeometry, THREE.LineBasicMaterial>;
  private models = new Map<string, Model>();
  private things = new Map<string, Thing>();
  private batches = new Map<string, THREE.InstancedMesh[][]>();
  private settling = true;
  private sorted = { at: new THREE.Vector3(1e9, 0, 0), dir: new THREE.Vector3() };
  private shade = { at: new THREE.Vector3(1e9, 0, 0), size: 0 };
  private last = 0;
  private slow = 0;
  private started = false;
  private gone = false;
  private still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private watcher: ResizeObserver;
  private host: HTMLElement;
  private untrack = () => {};
  private unfinger = () => {};
  private framed = false; // the first land shown sets a touch screen's view
  /** The land as the touch camera sees it: its height, and its edges in three.js's axes. */
  private ground: Ground = {
    height: (x, z) => (this.grid ? this.surfaceAt(x, -z) : 0),
    box: () => {
      const g = this.grid;
      return g ? { x0: g.x, x1: g.x + (g.nx - 1) * g.r, z0: -(g.y + (g.ny - 1) * g.r), z1: -g.y } : null;
    },
  };

  constructor(host: HTMLElement, quality?: Quality) {
    this.host = host;
    const phone = matchMedia('(pointer: coarse)').matches || Math.min(screen.width, screen.height) < 700;
    this.quality = quality ?? (phone ? 'low' : 'high');
    // `?webgl` in the address draws with WebGL 2, as a browser without WebGPU does: for checking that path.
    this.renderer = new THREE.WebGPURenderer({ antialias: false, powerPreference: 'high-performance', forceWebGL: new URLSearchParams(location.search).has('webgl') });
    this.canvas = this.renderer.domElement;
    this.canvas.style.cssText = 'display:block;width:100%;height:100%;touch-action:none;outline:none';
    host.append(this.canvas);
    this.renderer.toneMapping = THREE.AgXToneMapping;
    this.renderer.toneMappingExposure = 1.2;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;

    this.scene.fog = new THREE.Fog(MIST, 15, 1830);
    this.scene.add(new THREE.HemisphereLight(SKY_LIGHT, new THREE.Color().setRGB(0.1, 0.11, 0.07), 0.47 * Math.PI * 0.8));
    this.sun.castShadow = true;
    this.sun.shadow.bias = -0.0005;
    this.sun.shadow.autoUpdate = false; // drawn again only when what throws a shadow has moved
    this.scene.add(this.sun, this.sun.target);
    this.sky = sky();
    this.scene.add(this.sky);
    // The sky also lights the scene a little from every side, once the browser has given a device to draw with.
    void this.renderer.init().then(() => {
      if (this.gone) return;
      const pmrem = new THREE.PMREMGenerator(this.renderer);
      this.scene.environment = pmrem.fromScene(new THREE.Scene().add(sky())).texture;
      this.scene.environmentIntensity = 0.12;
      pmrem.dispose();
    });

    // The brush's ring. A closed line is drawn as an open one whose last point is its first.
    this.ring = new THREE.Line(
      new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(97 * 3), 3)),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.95, depthTest: false, depthWrite: false, fog: false }),
    );
    this.ring.frustumCulled = false;
    this.ring.renderOrder = 5;
    this.ring.visible = false;
    this.scene.add(this.ring);

    this.orbit = new OrbitControls(this.camera, this.canvas);
    Object.assign(this.orbit, { enableDamping: true, dampingFactor: 0.09, minDistance: 25, maxDistance: 1300, maxPolarAngle: 1.53, enablePan: true, zoomToCursor: true, screenSpacePanning: false });
    // The film's still camera: over the water at the valley's mouth, looking up it.
    this.camera.position.set(16, 46, 47);
    this.orbit.target.set(-8, 44, -133);
    this.look(false);
    this.untrack = trackpad(this.canvas, this.camera, this.orbit);
    this.unfinger = twoFingers(this.canvas, this.camera, this.orbit, this.ground);

    this.watcher = new ResizeObserver(() => this.fit());
    this.watcher.observe(host);
    this.setQuality(this.quality);
    this.orbit.update();
    void this.renderer.setAnimationLoop(this.tick);
  }

  setQuality(quality: Quality) {
    this.quality = quality;
    this.level = LEVELS[quality];
    this.pipeline?.dispose();
    this.pipeline = film(this.renderer, this.scene, this.camera, { samples: this.level.samples, shade: this.level.ao, glow: this.level.bloom });
    this.sun.shadow.mapSize.set(this.level.shadow, this.level.shadow);
    this.sun.shadow.needsUpdate = true;
    this.shade.size = 0;
    this.sorted.at.set(1e9, 0, 0);
    this.makeGrass();
    this.fit();
  }
  get qualityNow() {
    return this.quality;
  }
  /** Which way of drawing the browser gave: WebGPU, or WebGL 2 where it has none. Known once the first frame is drawn. */
  get drawnWith() {
    return (this.renderer.backend as { isWebGPUBackend?: boolean }).isWebGPUBackend ? 'WebGPU' : 'WebGL 2';
  }

  /** With `free`, one finger or the main button turns the camera; otherwise they paint. */
  look(free: boolean) {
    this.orbit.mouseButtons = { LEFT: free ? THREE.MOUSE.ROTATE : null, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.ROTATE };
    // Two fingers are touch.ts's: pan, pinch and twist, the same with every tool.
    this.orbit.touches = { ONE: free ? THREE.TOUCH.ROTATE : null, TWO: null };
  }

  // ---- models

  async load(files: Files) {
    // What a material looks like and which models stand stiff come from the pack's own text.
    const rigid = new Set<string>();
    for (const [path, file] of Object.entries(files)) {
      if (!path.endsWith('.toml') || typeof file !== 'string') continue;
      for (const m of file.matchAll(/^\[material\.(\w+)\]\s*\ncolou?r\s*=\s*\[([^\]]+)\]/gm)) {
        const rgb = m[2].split(',').map(Number);
        if (rgb.length === 3 && rgb.every(Number.isFinite)) this.paints.set(m[1], rgb as [number, number, number]);
      }
      for (const block of file.split(/^(?=\[asset\.)/m)) {
        const id = /^\[asset\.(\w+)\]/.exec(block)?.[1];
        if (id && /^collision\s*=\s*"box"/m.test(block)) rigid.add(id);
      }
    }
    const loader = new GLTFLoader();
    await Promise.all(
      Object.entries(files).filter(([path]) => path.endsWith('.glb')).map(async ([path, file]) => {
        const bytes = bytesOf(file);
        const { scene } = await loader.parseAsync(bytes.buffer as ArrayBuffer, '');
        const id = path.split('/').pop()!.slice(0, -4);
        const stiff = rigid.has(id);
        const full: Part[] = [];
        scene.updateMatrixWorld(true);
        scene.traverse((o) => {
          if (!(o instanceof THREE.Mesh)) return;
          full.push({ geometry: o.geometry.clone().applyMatrix4(o.matrixWorld), material: (o.material as THREE.Material).clone() });
        });
        const triangles = full.reduce((n, p) => n + (p.geometry.index?.count ?? p.geometry.getAttribute('position').count) / 3, 0);
        // A pack does not say which of its models are plants. Here a plant is a model with a crown's
        // worth of detail and nothing solid about it: it moves in the wind and shades itself.
        if (!stiff && triangles >= 600) for (const part of full) part.material = this.plant(part.material);
        // Far trees are drawn with fewer triangles. Small models are cheap enough as they are.
        const lods = triangles < 600 ? [full, full, full] : [full, [shell(full, 9, 16)], [shell(full, 6, 8)]];
        let tall = 0;
        for (const { geometry } of full) { geometry.computeBoundingBox(); tall = Math.max(tall, geometry.boundingBox!.max.y); }
        this.models.set(id, { lods, rigid: stiff, tall });
      }),
    );
  }

  /** A plant's material: it moves a little in the wind, shades itself, and lets the sun through its outer leaves. */
  private plant(from: THREE.Material) {
    const m = open(from);
    const p = positionGeometry, t = this.u.time;
    // The further from the ground, the more it moves. A gust passes over the valley, so near trees move together.
    const lift = max(p.y, 0);
    const phase: V = positionLocal.x.mul(0.13).add(positionLocal.z.mul(0.17));
    const gust = sin(t.mul(1.1).add(phase)).mul(0.6).add(sin(t.mul(2.7).add(phase.mul(1.7)).add(p.y.mul(0.4))).mul(0.4));
    const east = gust.mul(lift).mul(lift).mul(0.0011).add(sin(t.mul(3.1).add(p.z.mul(2)).add(phase)).mul(lift).mul(0.0035));
    const south = cos(t.mul(0.9).add(phase.mul(1.3))).mul(lift).mul(lift).mul(0.0007);
    m.positionNode = positionLocal.add(vec3(east, 0, south));
    // Leaves shade each other: darker towards the trunk and towards the ground.
    const clear = smoothstep(0.15, 2.4, length(p.xz)).mul(0.6).add(smoothstep(0, 9, p.y).mul(0.4));
    const base: V = vec4(materialColor as V);
    const shaded: V = base.rgb.mul(clear.mul(0.74).add(0.34));
    m.colorNode = vec4(shaded, base.a);
    // Looking towards the sun, the outer leaves let some of it through.
    const through = pow(max(dot(normalize(positionWorld.sub(cameraPosition)), xyz(SUN)), 0), 3);
    const leaf: V = m.vertexColors ? shaded.mul(vertexColor().rgb) : shaded;
    m.emissiveNode = leaf.mul(rgb(SUN_COLOUR)).mul(through.mul(clear).mul((SUN_POWER / Math.PI) * 0.55));
    return m;
  }

  // ---- the build

  show(built: Built) {
    const at = built.fields.height;
    const g = built.grid;
    if (!built.ok || !at || !g || at[1] !== g.nx * g.ny) return;
    if (!this.grid || this.grid.nx !== g.nx || this.grid.ny !== g.ny || this.grid.r !== g.r || this.grid.x !== g.x || this.grid.y !== g.y) this.lay(g, built.floats.subarray(at[0], at[0] + at[1]));
    this.goal = built.floats.slice(at[0], at[0] + at[1]);
    const water = built.fields.water;
    if (water) {
      let low = Infinity;
      for (let i = 0; i < water[1]; i++) low = Math.min(low, built.floats[water[0] + i]);
      this.waterGoal = low;
      if (!this.things.size) this.u.level.value = low;
    }
    this.paint(built);

    const kept = new Set<string>();
    for (const [name, asset, x, y, z, bearing, size] of built.instances) {
      kept.add(name);
      const old = this.things.get(name);
      const same = old?.asset === asset && Math.hypot(old.x - x, old.y - y) < 30;
      // What stood here in the last build keeps its height for now, and follows the land to its new one.
      const thing: Thing = same ? old : { asset, x, y, z, turn: 0, size, height: z };
      Object.assign(thing, { x, y, height: z, turn: Math.PI - (bearing * Math.PI) / 180, size });
      this.things.set(name, thing);
    }
    // What the new build no longer places is gone at once: nothing here pretends to grow or wither.
    for (const name of this.things.keys()) if (!kept.has(name)) this.things.delete(name);
    if (this.still) this.settle();
    this.settling = true;
  }

  private settle() {
    this.now.set(this.goal);
    this.u.level.value = this.waterGoal;
    for (const t of this.things.values()) t.z = t.height;
  }

  /** The ground's materials: each one's share at every post, drawn in the colour its pack gives it. */
  private paint(built: Built) {
    const g = this.grid!;
    const names = Object.keys(built.fields).filter((k) => k.startsWith('ground.')).map((k) => k.slice(7)).sort().slice(0, 8);
    const data = [new Uint8Array(g.nx * g.ny * 4), new Uint8Array(g.nx * g.ny * 4)];
    names.forEach((name, n) => {
      const [from] = built.fields[`ground.${name}`];
      const out = data[n >> 2];
      for (let i = 0; i < g.nx * g.ny; i++) out[i * 4 + (n & 3)] = Math.round(Math.min(1, Math.max(0, built.floats[from + i])) * 255);
      const rgb = this.paints.get(name) ?? [0.4, 0.4, 0.4];
      this.u.colours[n].value.set(rgb[0], rgb[1], rgb[2]);
    });
    for (let n = names.length; n < 8; n++) this.u.colours[n].value.set(0, 0, 0);
    data.forEach((bytes, n) => {
      (this.weights[n].image.data as Uint8Array).set(bytes);
      this.weights[n].needsUpdate = true;
    });
    // Two fields a world may give for the reader's use: `way`, the metres to the nearest road, and
    // `cover`, how thick the grass is. Without them there is no track and no grass.
    const marks = this.marks!.image.data as Uint8Array;
    const way = built.fields.way?.[0], cover = built.fields.cover?.[0];
    for (let i = 0; i < g.nx * g.ny; i++) {
      marks[i * 2] = way === undefined ? 255 : Math.round(Math.min(1, Math.max(0, built.floats[way + i] / WAY_REACH)) * 255);
      marks[i * 2 + 1] = cover === undefined ? 0 : Math.round(Math.min(1, Math.max(0, built.floats[cover + i])) * 255);
    }
    this.marks!.needsUpdate = true;
  }


  /** Makes the land, the water, the grass and their textures for a grid of this size. */
  private lay(g: Grid, start: Float32Array) {
    for (const old of [this.land, this.sea]) if (old) { this.scene.remove(old); old.geometry.dispose(); (old.material as THREE.Material).dispose(); }
    this.grid = g;
    const count = g.nx * g.ny;
    this.now = Float32Array.from(start);
    this.goal = Float32Array.from(start);
    // A touch screen opens on a top quarter view of the same place: two fingers move a map well,
    // a view toward the horizon badly.
    if (!this.framed && matchMedia('(pointer: coarse)').matches) quarterView(this.camera, this.orbit, this.ground, 330);
    this.framed = true;
    this.halves = new Uint16Array(count);
    this.heightMap?.dispose();
    this.heightMap = new THREE.DataTexture(this.halves, g.nx, g.ny, THREE.RedFormat, THREE.HalfFloatType);
    this.heightMap.magFilter = this.heightMap.minFilter = THREE.LinearFilter;
    for (const w of this.weights) w.dispose();
    this.weights = [0, 1].map(() => {
      const t = new THREE.DataTexture(new Uint8Array(count * 4), g.nx, g.ny, THREE.RGBAFormat);
      t.magFilter = t.minFilter = THREE.LinearFilter;
      return t;
    });
    this.marks?.dispose();
    this.marks = new THREE.DataTexture(new Uint8Array(count * 2), g.nx, g.ny, THREE.RGFormat);
    this.marks.magFilter = this.marks.minFilter = THREE.LinearFilter;
    this.u.posts.value.set(g.x, g.y, 1 / g.r, 0);
    this.u.cells.value.set(g.nx, g.ny);
    // A post's centre is a texel's centre.
    this.u.grid.value.set(g.x - g.r / 2, g.y - g.r / 2, 1 / (g.nx * g.r), 1 / (g.ny * g.r));

    const geometry = new THREE.BufferGeometry();
    const position = new Float32Array(count * 3);
    for (let j = 0, k = 0; j < g.ny; j++) for (let i = 0; i < g.nx; i++, k++) {
      position[k * 3] = g.x + i * g.r;
      position[k * 3 + 1] = start[k];
      position[k * 3 + 2] = -(g.y + j * g.r);
    }
    const index = new Uint32Array((g.nx - 1) * (g.ny - 1) * 6);
    for (let j = 0, n = 0; j < g.ny - 1; j++) for (let i = 0; i < g.nx - 1; i++) {
      const a = j * g.nx + i, b = a + 1, c = a + g.nx, d = c + 1;
      index.set([a, b, d, a, d, c], n);
      n += 6;
    }
    geometry.setIndex(new THREE.BufferAttribute(index, 1));
    geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
    geometry.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(count * 3), 3));
    const width = (g.nx - 1) * g.r, depth = (g.ny - 1) * g.r;
    geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(g.x + width / 2, 100, -(g.y + depth / 2)), Math.hypot(width, depth, 800) / 2);
    this.land = new THREE.Mesh(geometry, this.makeGround());
    this.land.castShadow = this.land.receiveShadow = true;
    this.sea = this.makeSea(g);
    this.scene.add(this.land, this.sea);
    this.makeGrass();
  }

  /** The ground's colour at a place in the grid's textures: its pack's colours, each by its material's share there. */
  private mixed(uv: V): V {
    const a: V = texture(this.weights[0], uv), b: V = texture(this.weights[1], uv);
    let paint: V = vec3(0), total: V = float(0);
    [a.r, a.g, a.b, a.a, b.r, b.g, b.b, b.a].forEach((share: V, n) => {
      // Sharpened, so two materials meet along a line and not across a wide smear.
      const k: V = share.mul(share).mul(share.mul(-2).add(3));
      paint = paint.add(this.u.colours[n].mul(k.mul(k)));
      total = total.add(k.mul(k));
    });
    return paint.div(max(total, 1e-4));
  }

  private makeGround() {
    const material = new THREE.MeshStandardNodeMaterial({ roughness: 0.94, metalness: 0 });
    const u = this.u, at = positionWorld;
    const plan: V = vec2(at.x, at.z.negate());
    const steep: V = smoothstep(0.34, 0.72, float(1).sub(abs(normalize(normalWorldGeometry).y)));
    // Where two materials meet, the line wanders as it does on real ground.
    const wander = vec2(n2(plan.mul(0.09)), n2(plan.mul(0.09).add(31))).sub(0.5).mul(9).add(vec2(n2(plan.mul(0.43)), n2(plan.mul(0.43).add(7))).sub(0.5).mul(2.4));
    let paint: V = this.mixed(plan.add(wander).sub(u.grid.xy).mul(u.grid.zw));
    const grain = fbm2(plan.mul(0.55)).mul(0.6).add(n2(plan.mul(2.9)).mul(0.25)).add(n2(plan.mul(0.045)).mul(0.45));
    paint = paint.mul(grain.mul(0.5).add(0.7));
    // Steep ground shows its beds: darker, with streaks that follow the height.
    const beds = n2(vec2(plan.x.mul(0.05).add(plan.y.mul(0.03)), at.y.mul(0.42).add(n2(plan.mul(0.03)).mul(5))));
    paint = mix(paint, paint.mul(beds.mul(0.55).add(0.55)), steep);
    // A road's track: gravel worn in two ruts, grass creeping in from its edges and along its crown.
    const way: V = texture(this.marks!, plan.sub(u.grid.xy).mul(u.grid.zw)).r.mul(WAY_REACH).add(n2(plan.mul(0.7)).sub(0.5).mul(0.7));
    let gravel: V = vec3(0.47, 0.41, 0.33).mul(n2(plan.mul(5)).mul(0.3).add(n2(plan.mul(17)).mul(0.16)).add(0.72));
    gravel = gravel.mul(float(1).sub(fall(0.1, 0.5, abs(way.sub(0.95))).mul(0.22)));
    gravel = mix(gravel, paint, fall(0, 0.5, way).mul(smoothstep(0.35, 0.7, n2(plan.mul(1.9)))).mul(0.8));
    paint = mix(paint, mix(paint, gravel, 0.35), fall(2.2, 4.2, way));
    paint = mix(paint, gravel, fall(1.75, 2.25, way));
    // Wet at the water's edge, darker under it.
    paint = paint.mul(float(1).sub(fall(u.level.sub(0.15), u.level.add(1.1), at.y).mul(0.42)));
    material.colorNode = paint;

    // Small relief the height field is too coarse to hold, fading with distance.
    const reach = float(1).sub(smoothstep(45, 380, length(positionView)));
    const relief = fbm2(plan.mul(0.9)).mul(0.55).add(n2(plan.mul(3.7)).mul(0.25)).add(steep.mul(n2(vec2(plan.x.mul(0.35).add(plan.y.mul(0.2)), at.y.mul(1.6)))).mul(1.2));
    const bump: V = relief.mul(steep.mul(0.5).add(0.16)).mul(reach);
    const flat: V = normalize(normalViewGeometry);
    const sx = positionView.dFdx(), sy = positionView.dFdy();
    const r1 = cross(sy, flat), r2 = cross(flat, sx), det = dot(sx, r1);
    material.normalNode = normalize(flat.mul(abs(det)).sub(r1.mul(bump.dFdx()).add(r2.mul(bump.dFdy())).mul(sign(det))));
    return material;
  }

  /**
   * Grass, where the world's `cover` field says it grows. One square of tufts follows the eye: a
   * tuft that leaves one side of the square comes back in on the other, standing on the ground there.
   */
  private makeGrass() {
    if (this.grass) { this.scene.remove(this.grass); this.grass.geometry.dispose(); (this.grass.material as THREE.Material).dispose(); this.grass = null; }
    const { tufts, span } = this.level;
    if (!tufts || !this.grid) return;
    const side = Math.floor(Math.sqrt(tufts));
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(tuft(), 3));
    geometry.instanceCount = side * side;
    const u = this.u, t = u.time;
    u.span.value = span;
    const material = new THREE.MeshStandardNodeMaterial({ roughness: 0.82, metalness: 0, side: THREE.DoubleSide });

    // Each tuft's place in the square comes from its number alone: no list of places is kept.
    const pick = (n: number): V => hash(instanceIndex.add(n * side * side));
    const number = float(instanceIndex), row = floor(number.div(side)), column = number.sub(row.mul(side));
    const root = vec2(column.add(pick(0)), row.add(pick(1))).mul(span / side);
    const kind = pick(2), own = pick(3);
    const half = u.span.mul(0.5);
    const wrapped: V = root.sub(u.focus.xz).add(half);
    const from: V = wrapped.sub(floor(wrapped.div(u.span)).mul(u.span)).sub(half);
    const at: V = u.focus.xz.add(from);
    const plan: V = vec2(at.x, at.y.negate());
    const uv: V = plan.sub(u.grid.xy).mul(u.grid.zw);
    // The ground exactly as its triangles draw it, so a root is neither buried nor in the air.
    const cell: V = clamp(plan.sub(u.posts.xy).mul(u.posts.z), vec2(0), u.cells.sub(1.001));
    const corner = ivec2(cell), f: V = fract(cell);
    const post = (dx: number, dy: number): V => textureLoad(this.heightMap!, corner.add(ivec2(dx, dy))).r;
    const ha = post(0, 0), hb = post(1, 0), hc = post(0, 1), hd = post(1, 1);
    const ground: V = select(f.x.greaterThan(f.y), ha.add(hb.sub(ha).mul(f.x)).add(hd.sub(hb).mul(f.y)), ha.add(hc.sub(ha).mul(f.y)).add(hd.sub(hc).mul(f.x)));
    const inside = step(0, uv.x).mul(step(uv.x, 1)).mul(step(0, uv.y)).mul(step(uv.y, 1));
    const cover: V = texture(this.marks!, uv).g;
    const away = distance(cameraPosition, vec3(at.x, ground, at.y));
    // Thicker cover keeps more of the tufts; far ones shrink away before the square's edge.
    const size: V = own.mul(0.5).add(0.42).mul(step(kind, cover.mul(1.15).sub(0.08))).mul(step(u.level.add(0.2), ground)).mul(inside)
      .mul(fall(0.72, 0.98, length(from).div(half))).mul(fall(95, 150, away));
    const turn = own.mul(Math.PI * 2);
    const blade = positionGeometry;
    // From further off a blade is drawn wider, so it does not fall between pixels.
    const wide = away.mul(0.028).add(1);
    const shape = vec3(blade.x.mul(cos(turn)).sub(blade.z.mul(sin(turn))).mul(wide), blade.y, blade.x.mul(sin(turn)).add(blade.z.mul(cos(turn))).mul(wide));
    const gust = sin(t.mul(1.3).add(at.x.mul(0.21)).add(at.y.mul(0.17))).mul(0.6).add(sin(t.mul(3.4).add(at.x.mul(1.1)).sub(at.y.mul(0.7))).mul(0.3)).add(sin(t.mul(0.5).sub(at.x.mul(0.04)).add(at.y.mul(0.05))));
    const bend = vec3(gust, 0, gust.mul(0.45)).mul(blade.y.mul(blade.y).mul(0.13));
    material.positionNode = vec3(at.x, ground.sub(0.05), at.y).add(shape.add(bend).mul(size));
    // The colour of the ground it stands on, darker at the root where blades shade each other.
    const paint = this.mixed(uv).mul(fbm2(plan.mul(0.55)).mul(0.3).add(n2(plan.mul(0.045)).mul(0.22)).add(0.72));
    const tip = mix(vec3(1.02, 1.3, 0.78), vec3(1.42, 1.34, 0.72), smoothstep(0.68, 1, kind));
    material.colorNode = paint.mul(mix(vec3(0.5), tip, blade.y)).toVertexStage(); // worked out once a corner, not once a pixel
    // Lit as the ground under it is, whichever way a blade faces.
    material.normalNode = transformNormalToView(vec3(0, 1, 0));
    this.grass = new THREE.Mesh(geometry, material);
    this.grass.frustumCulled = false;
    this.grass.receiveShadow = true;
    this.scene.add(this.grass);
  }

  /** The water: its colour comes from the compiled depth, as in the film. */
  private makeSea(g: Grid) {
    const material = new THREE.MeshStandardNodeMaterial({ roughness: 0.16, metalness: 0, transparent: true });
    const u = this.u, t = u.time;
    // One flat sheet, far wider than the grid, lifted to the water level.
    material.positionNode = vec3(positionLocal.x, u.level, positionLocal.z);
    const plan: V = vec2(positionWorld.x, positionWorld.z.negate());
    const chop = (p: V): V => fbm2(p.mul(vec2(0.25, 1.11)).mul(1.26).add(vec2(t.mul(0.11), t.mul(0.23)))).mul(0.6).add(fbm2(p.mul(vec2(0.9, 0.5)).mul(0.7).sub(vec2(t.mul(0.17), 0))).mul(0.4));
    const ramp = (f: V): V => {
      let c: V = mix(vec3(0.92, 0.99, 1), vec3(0.82, 0.96, 0.9), smoothstep(0, 0.31, f));
      c = mix(c, vec3(0.065, 0.62, 0.52), smoothstep(0.31, 0.42, f));
      c = mix(c, vec3(0.017, 0.29, 0.34), smoothstep(0.42, 0.8, f));
      return mix(c, vec3(0.002, 0.075, 0.16), smoothstep(0.8, 1, f));
    };
    const uv: V = plan.sub(u.grid.xy).mul(u.grid.zw);
    const inside = step(0, uv.x).mul(step(uv.x, 1)).mul(step(0, uv.y)).mul(step(uv.y, 1));
    const deep: V = mix(float(5), u.level.sub(texture(this.heightMap!, clamp(uv, 0.002, 0.998)).r), inside);
    const away = length(positionView);
    // Far off, the ripples are smaller than a pixel: use what they average to.
    const ripple = mix(chop(plan), float(0.5), smoothstep(30, 260, away));
    // A wash that runs up the shore and back.
    const wash = sin(deep.mul(9).sub(t.mul(1.2)).add(n2(plan.mul(0.12)).mul(6))).mul(0.5).add(0.5);
    const foam = fall(0.02, 0.32, deep).mul(wash.mul(0.45).add(0.55));
    const water = ramp(deep.mul(0.13).add(0.2).add(ripple.sub(0.5).mul(0.2)));
    material.colorNode = vec4(mix(water, vec3(0.92, 0.99, 1), foam), smoothstep(-0.04, 0.04, deep).mul(clamp(deep.mul(0.5).add(0.62).add(foam), 0, 1)));

    const e = 0.35, here = chop(plan);
    const tilt: V = vec2(chop(plan.add(vec2(e, 0))).sub(here), chop(plan.add(vec2(0, e))).sub(here)).div(e);
    const calm = float(1).sub(smoothstep(25, 240, away).mul(0.85)).mul(0.32);
    material.normalNode = transformNormalToView(normalize(vec3(tilt.x.negate().mul(calm), 1, tilt.y.mul(calm))));
    // Far water is many small waves in one pixel: its shine is wider and weaker.
    material.roughnessNode = mix(float(0.16), float(0.42), smoothstep(30, 420, away));
    const glint = smoothstep(0.52, 0.8, n2(plan.mul(1.7).add(vec2(t.mul(0.9), t.mul(-0.6)))).mul(0.6).add(n2(plan.mul(0.31).sub(t.mul(0.12))).mul(0.4)));
    material.setupLightingModel = () => new Glinting(glint);

    const width = (g.nx - 1) * g.r, depth = (g.ny - 1) * g.r;
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000).rotateX(-Math.PI / 2).translate(g.x + width / 2, 0, -(g.y + depth / 2)), material);
    sea.receiveShadow = true;
    sea.frustumCulled = false;
    return sea;
  }

  // ---- reading the land

  private heightAt(x: number, y: number) {
    const g = this.grid;
    if (!g) return 0;
    const u = Math.min(g.nx - 1.001, Math.max(0, (x - g.x) / g.r)), v = Math.min(g.ny - 1.001, Math.max(0, (y - g.y) / g.r));
    const i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, k = j * g.nx + i, h = this.now;
    return (h[k] * (1 - a) + h[k + 1] * a) * (1 - b) + (h[k + g.nx] * (1 - a) + h[k + g.nx + 1] * a) * b;
  }
  private surfaceAt(x: number, y: number) {
    return Math.max(this.u.level.value, this.heightAt(x, y));
  }

  /** Where the pointer meets the land or the water, in via's metres. */
  pick(clientX: number, clientY: number): P | null {
    const g = this.grid;
    if (!g) return null;
    const box = this.canvas.getBoundingClientRect();
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2(((clientX - box.left) / box.width) * 2 - 1, 1 - ((clientY - box.top) / box.height) * 2), this.camera);
    const { origin: o, direction: d } = ray.ray;
    const gap = (t: number) => o.y + d.y * t - this.surfaceAt(o.x + d.x * t, -(o.z + d.z * t));
    let near = 0;
    for (let t = 0, step = 1.5; t < 2600; t += step, step *= 1.012) {
      if (gap(t) <= 0) {
        let far = t;
        for (let i = 0; i < 14; i++) { const mid = (near + far) / 2; if (gap(mid) > 0) near = mid; else far = mid; }
        const x = o.x + d.x * far, y = -(o.z + d.z * far);
        const inside = x >= g.x && y >= g.y && x <= g.x + (g.nx - 1) * g.r && y <= g.y + (g.ny - 1) * g.r;
        return inside ? [x, y] : null;
      }
      near = t;
    }
    return null;
  }

  private brush: { at: P; size: number } | null = null;
  cursor(at: P | null, size = 0, colour = 0xffffff) {
    this.brush = at && { at, size };
    this.ring.material.color.setHex(colour);
  }

  private drawRing() {
    this.ring.visible = !!this.brush;
    if (!this.brush) return;
    const p = this.ring.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const a = (i / (p.count - 1)) * Math.PI * 2;
      const x = this.brush.at[0] + Math.cos(a) * this.brush.size, y = this.brush.at[1] + Math.sin(a) * this.brush.size;
      p.setXYZ(i, x, this.surfaceAt(x, y) + 0.5, -y);
    }
    p.needsUpdate = true;
  }

  // ---- each frame

  private drape() {
    const g = this.grid!, land = this.land!;
    const p = land.geometry.getAttribute('position') as THREE.BufferAttribute;
    const q = land.geometry.getAttribute('normal') as THREE.BufferAttribute;
    const h = this.now, pa = p.array as Float32Array, na = q.array as Float32Array, nx = g.nx, ny = g.ny, r = g.r;
    for (let j = 0, k = 0; j < ny; j++) for (let i = 0; i < nx; i++, k++) {
      pa[k * 3 + 1] = h[k];
      const w = i ? k - 1 : k, e = i < nx - 1 ? k + 1 : k, s = j ? k - nx : k, n = j < ny - 1 ? k + nx : k;
      const dx = (h[w] - h[e]) / ((e - w) * r || 1), dz = (h[n] - h[s]) / (((n - s) / nx) * r || 1), l = 1 / Math.hypot(dx, 1, dz);
      na[k * 3] = dx * l; na[k * 3 + 1] = l; na[k * 3 + 2] = dz * l;
      this.halves[k] = THREE.DataUtils.toHalfFloat(h[k]);
    }
    p.needsUpdate = q.needsUpdate = this.heightMap!.needsUpdate = true;
  }


  /** Sorts every placed model into near, middle and far by its distance from the eye, and writes where each stands. */
  private place() {
    const eye = this.camera.position;
    const ahead = this.camera.getWorldDirection(new THREE.Vector3());
    this.sorted.at.copy(eye);
    this.sorted.dir.copy(ahead);
    const { near, mid } = this.level;
    // What the eye can see, and a little past its edges, so that turning shows nothing coarse before the next sort.
    const lens = this.camera, up0 = Math.tan((lens.fov * Math.PI) / 360), spare = 0.16;
    const tall = Math.tan(Math.atan(up0) + spare), wide = Math.tan(Math.atan(up0 * lens.aspect) + spare);
    const wider = new THREE.Matrix4().makePerspective(-wide * lens.near, wide * lens.near, tall * lens.near, -tall * lens.near, lens.near, lens.far);
    lens.updateMatrixWorld();
    const seen = new THREE.Frustum().setFromProjectionMatrix(wider.multiply(lens.matrixWorldInverse));
    const ball = new THREE.Sphere();
    const groups = new Map<string, Thing[][]>();
    for (const t of this.things.values()) {
      const dx = t.x - eye.x, dz = -t.y - eye.z, far = Math.hypot(dx, dz, t.z - eye.y);
      // Behind the eye and too far to throw a shadow into view: not drawn.
      if (dx * ahead.x + dz * ahead.z < -90 && far > 140) continue;
      const height = (this.models.get(t.asset)?.tall ?? 8) * t.size;
      // How far a model keeps its detail goes by how tall it stands: a bush is a few pixels where a fir is not.
      const keeps = Math.min(1.25, Math.max(0.3, height / 9));
      let lod = far < near * keeps ? 0 : far < mid * keeps ? 1 : 2;
      // Out of sight, a model is only there for the shadow it may throw into view: its outline does.
      ball.center.set(t.x, t.z + height / 2, -t.y);
      ball.radius = height * 0.75 + 2;
      if (!seen.intersectsSphere(ball)) lod = far < near ? Math.max(lod, 1) : 2;
      const lists = groups.get(t.asset) ?? groups.set(t.asset, [[], [], []]).get(t.asset)!;
      lists[lod].push(t);
    }
    for (const [asset, lods] of this.batches) if (!groups.has(asset)) for (const meshes of lods) for (const m of meshes) m.count = 0;
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), at = new THREE.Vector3(), s = new THREE.Vector3();
    for (const [asset, lists] of groups) {
      const model = this.models.get(asset);
      if (!model) continue;
      const batch = this.batches.get(asset) ?? this.batches.set(asset, [[], [], []]).get(asset)!;
      lists.forEach((list, lod) => {
        let meshes = batch[lod];
        if (list.length && (!meshes.length || meshes[0].instanceMatrix.count < list.length)) {
          for (const old of meshes) { this.scene.remove(old); old.dispose(); }
          meshes = batch[lod] = model.lods[lod].map(({ geometry, material }) => {
            const mesh = new THREE.InstancedMesh(geometry, material, Math.ceil(list.length * 1.4) + 16);
            mesh.castShadow = lod < 2;
            mesh.receiveShadow = true;
            mesh.frustumCulled = false;
            this.scene.add(mesh);
            return mesh;
          });
        }
        list.forEach((t, i) => {
          m.compose(at.set(t.x, t.z, -t.y), q.setFromAxisAngle(up, t.turn), s.setScalar(t.size));
          for (const mesh of meshes) mesh.setMatrixAt(i, m);
        });
        for (const mesh of meshes) { mesh.count = list.length; mesh.instanceMatrix.needsUpdate = true; }
      });
    }
    this.sun.shadow.needsUpdate = true;
  }

  /** Keeps the sun's shadow over the part of the valley in view. */
  private shadow() {
    const eye = this.camera.position;
    const reach = eye.distanceTo(this.orbit.target);
    const size = Math.min(560, Math.max(110, reach * 0.95));
    const ahead = this.camera.getWorldDirection(new THREE.Vector3());
    const focus = eye.clone().addScaledVector(ahead, Math.min(reach, size * 0.9));
    focus.y = this.surfaceAt(focus.x, -focus.z);
    if (focus.distanceTo(this.shade.at) < size * 0.1 && Math.abs(size - this.shade.size) < size * 0.12) return;
    this.shade.at.copy(focus);
    this.shade.size = size;
    this.sun.target.position.copy(focus);
    this.sun.position.copy(focus).addScaledVector(SUN, 1400);
    Object.assign(this.sun.shadow.camera, { left: -size, right: size, top: size, bottom: -size, near: 50, far: 2600 });
    this.sun.shadow.camera.updateProjectionMatrix();
    this.sun.shadow.normalBias = (size * 2) / this.level.shadow * 2.2;
    this.sun.target.updateMatrixWorld();
    this.sun.shadow.needsUpdate = true;
  }

  private tick = (time: number) => {
    this.started = true;
    const gap = time - this.last;
    const dt = Math.max(0, Math.min(0.05, gap / 1000 || 0));
    // Too slow for this machine: step the quality down, once it is clear it is not a hiccup. A long
    // gap is a page that was out of view, not a slow frame.
    if (this.last && !this.settling && this.quality !== 'low' && gap < 250 && document.visibilityState === 'visible') {
      this.slow = gap > 30 ? this.slow + 1 : Math.max(0, this.slow - 2);
      if (this.slow > 90) { this.slow = 0; this.setQuality(this.quality === 'high' ? 'medium' : 'low'); }
    }
    this.last = time;
    this.orbit.update();
    if (!this.grid) return;
    // The eye stays above the ground.
    const floor = this.surfaceAt(this.camera.position.x, -this.camera.position.z) + 2.5;
    if (this.camera.position.y < floor) this.camera.position.y = floor;

    if (this.settling) {
      // The land and the water move from the last build to the new one over a moment.
      const k = 1 - Math.exp(-dt * 12);
      let left = 0;
      for (let i = 0; i < this.now.length; i++) {
        const d = this.goal[i] - this.now[i];
        this.now[i] += d * k;
        if (d > left || -d > left) left = Math.abs(d);
      }
      const rise = this.waterGoal - this.u.level.value;
      this.u.level.value += rise * k;
      for (const t of this.things.values()) t.z += (t.height - t.z) * k;
      if (left <= 0.01 && Math.abs(rise) <= 0.005) { this.settle(); this.settling = false; }
      this.drape();
      this.place();
    } else {
      const ahead = this.camera.getWorldDirection(new THREE.Vector3());
      if (this.camera.position.distanceTo(this.sorted.at) > 14 || ahead.dot(this.sorted.dir) < 0.992) this.place();
    }
    this.shadow();
    if (this.grass) {
      // The square of grass sits ahead of the eye, and is put away when the eye is high above the ground.
      const eye = this.camera.position, ahead = this.camera.getWorldDirection(new THREE.Vector3());
      const reach = this.u.span.value * 0.4;
      this.u.focus.value.set(eye.x + ahead.x * reach, 0, eye.z + ahead.z * reach);
      this.grass.visible = eye.y - this.surfaceAt(eye.x, -eye.z) < 170;
    }
    if (!this.still) this.u.time.value = time / 1000;
    this.drawRing();
    this.sky.position.copy(this.camera.position);
    this.sky.scale.setScalar(4000);
    this.pipeline?.render();
  };

  /** Runs the scene forward without waiting for the screen: for checks, and for a page that is not in view. */
  advance(seconds: number) {
    if (!this.started) return;
    for (let t = 0; t < seconds; t += 1 / 30) {
      this.tick(this.last + 1000 / 30);
      this.slow = 0;
    }
    this.last = performance.now();
  }

  private fit() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, this.level.pixels));
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    // The film's lens across a wide frame; a tall frame keeps its width of view.
    this.camera.fov = Math.min(62, (2 * Math.atan(Math.tan((63.6 * Math.PI) / 360) / Math.max(w / h, 0.9)) * 180) / Math.PI);
    this.camera.updateProjectionMatrix();
  }

  dispose() {
    this.gone = true;
    void this.renderer.setAnimationLoop(null);
    this.untrack();
    this.unfinger();
    this.watcher.disconnect();
    this.orbit.dispose();
    this.pipeline?.dispose();
    this.renderer.dispose();
    this.canvas.remove();
  }
}

/**
 * A cheaper stand-in for a model seen from far away: its outline, measured in rings up its height
 * and wedges round its trunk, closed into one skin and coloured as the model is there.
 */
function shell(parts: Part[], sides: number, bands: number): Part {
  let low = Infinity, high = -Infinity;
  for (const { geometry } of parts) {
    const p = geometry.getAttribute('position');
    for (let i = 0; i < p.count; i++) { low = Math.min(low, p.getY(i)); high = Math.max(high, p.getY(i)); }
  }
  low = Math.max(low, 0);
  const reach = new Float32Array(sides * bands);
  const tint = new Float32Array(sides * bands * 4);
  for (const { geometry } of parts) {
    const p = geometry.getAttribute('position'), c = geometry.getAttribute('color');
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i), r = Math.hypot(x, z);
      const band = Math.min(bands - 1, Math.max(0, Math.floor(((y - low) / (high - low)) * bands)));
      const side = Math.floor(((Math.atan2(z, x) / (Math.PI * 2) + 1) % 1) * sides) % sides;
      const k = band * sides + side;
      reach[k] = Math.max(reach[k], r);
      // What is seen from outside is what is furthest out.
      const w = r * r + 0.01;
      tint[k * 4] += (c ? c.getX(i) : 0.5) * w;
      tint[k * 4 + 1] += (c ? c.getY(i) : 0.5) * w;
      tint[k * 4 + 2] += (c ? c.getZ(i) : 0.5) * w;
      tint[k * 4 + 3] += w;
    }
  }
  const position: number[] = [], colour: number[] = [], index: number[] = [];
  const step = (high - low) / bands;
  for (let b = 0; b < bands; b++) for (let k = 0; k < sides; k++) {
    const at = b * sides + k;
    // A wedge with nothing in it takes its neighbours' reach, so the skin has no holes.
    const r = Math.max(reach[at] * 0.86, 0.5 * Math.max(reach[b * sides + ((k + 1) % sides)], reach[b * sides + ((k + sides - 1) % sides)]) * 0.86, 0.04);
    const a = ((k + 0.5) / sides) * Math.PI * 2;
    const w = tint[at * 4 + 3] || 1;
    const shade = tint[at * 4 + 3] ? 0.78 : 0.3;
    // Each ring is two rows: wide at its foot, drawn in under the ring above, like a bough.
    for (const [up, out] of [[0.08, 1], [0.92, 0.42]] as const) {
      position.push(Math.cos(a) * r * out, low + (b + up) * step, Math.sin(a) * r * out);
      colour.push((tint[at * 4] / w) * shade, (tint[at * 4 + 1] / w) * shade, (tint[at * 4 + 2] / w) * shade);
    }
  }
  const row = (b: number, half: number, k: number) => (b * sides + (k % sides)) * 2 + half;
  for (let b = 0; b < bands; b++) for (let k = 0; k < sides; k++) {
    index.push(row(b, 0, k), row(b, 1, k), row(b, 0, k + 1), row(b, 0, k + 1), row(b, 1, k), row(b, 1, k + 1));
    if (b < bands - 1) index.push(row(b, 1, k), row(b + 1, 0, k), row(b, 1, k + 1), row(b, 1, k + 1), row(b + 1, 0, k), row(b + 1, 0, k + 1));
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colour, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return { geometry, material: parts[0].material };
}
