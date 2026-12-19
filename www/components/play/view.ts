import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { bytesOf, type Built, type Files } from './via';
import type { P } from './strokes';

// Draws what the compiler returned: the height field, the ground's materials, the water and the
// placed models. Nothing here decides where anything is. via is x east, y north, z up; three.js is
// x east, y up, z south.
//
// The light, the air and the water follow the film on the home page (examples/showreel/short/
// landscape.py): the same sun, sky gradient, mist and depth-coloured water, in linear colour.

const SUN = new THREE.Vector3(-0.92, 0.54, -0.3).normalize(); // towards the sun
const SUN_COLOUR = new THREE.Color().setRGB(1, 0.71, 0.39);
const SKY_LIGHT = new THREE.Color().setRGB(0.42, 0.72, 1.0);
const MIST = new THREE.Color().setRGB(0.38, 0.57, 0.83);
const HORIZON = new THREE.Color().setRGB(2.7 * 0.47, 2.45 * 0.47, 2.04 * 0.47);
const ZENITH = new THREE.Color().setRGB(0.25 * 0.47, 0.65 * 0.47, 1.18 * 0.47);

const WAY_REACH = 16; // metres: past this a road is not near

export type Quality = 'high' | 'medium' | 'low';
const LEVELS: Record<Quality, { pixels: number; samples: number; shadow: number; ao: boolean; bloom: boolean; near: number; mid: number; tufts: number; span: number }> = {
  high: { pixels: 2, samples: 4, shadow: 4096, ao: true, bloom: true, near: 170, mid: 460, tufts: 110_000, span: 150 },
  medium: { pixels: 1.5, samples: 4, shadow: 2048, ao: false, bloom: true, near: 110, mid: 340, tufts: 42_000, span: 110 },
  low: { pixels: 1, samples: 0, shadow: 1024, ao: false, bloom: false, near: 60, mid: 220, tufts: 0, span: 0 },
};

const NOISE = /* glsl */ `
float h2(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
float fbm2(vec2 p) { return n2(p) * .5 + n2(p * 2.03 + 11.) * .3 + n2(p * 4.1 + 23.) * .2; }
`;

type Part = { geometry: THREE.BufferGeometry; material: THREE.Material };
type Model = { lods: Part[][]; rigid: boolean };
type Thing = { asset: string; x: number; y: number; z: number; turn: number; size: number; shown: number; goal: number; height: number; wait: number };
type Grid = { nx: number; ny: number; x: number; y: number; r: number };

export class View {
  readonly canvas: HTMLCanvasElement;
  readonly orbit: OrbitControls;
  private renderer: THREE.WebGLRenderer;
  private composer: EffectComposer;
  private ao: GTAOPass;
  private bloom: UnrealBloomPass;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(38.5, 1, 1.5, 9000);
  private sun = new THREE.DirectionalLight(SUN_COLOUR, 8.7);
  private sky: THREE.Mesh;
  private quality: Quality;
  private level = LEVELS.high;

  private grid: Grid | null = null;
  private land: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial> | null = null;
  private sea: THREE.Mesh | null = null;
  private now = new Float32Array(0);
  private goal = new Float32Array(0);
  private halves = new Uint16Array(0);
  private heightMap: THREE.DataTexture | null = null;
  private weights: THREE.DataTexture[] = [];
  private marks: THREE.DataTexture | null = null;
  private grass: THREE.Mesh<THREE.InstancedBufferGeometry, THREE.MeshStandardMaterial> | null = null;
  private paints = new Map<string, [number, number, number]>();
  private shared = {
    uTime: { value: 0 },
    uLevel: { value: 0 },
    uGrid: { value: new THREE.Vector4(0, 0, 1, 1) },
    uHeight: { value: null as THREE.Texture | null },
    uW0: { value: null as THREE.Texture | null },
    uW1: { value: null as THREE.Texture | null },
    uColours: { value: Array.from({ length: 8 }, () => new THREE.Vector3()) },
    uMarks: { value: null as THREE.Texture | null },
    uPosts: { value: new THREE.Vector4(0, 0, 1, 2) }, // the grid's corner, posts per metre, posts across
    uFocus: { value: new THREE.Vector3() },
    uSpan: { value: 1 },
    uEye: { value: new THREE.Vector3() },
  };
  private waterGoal = 0;

  private ring: THREE.LineLoop<THREE.BufferGeometry, THREE.LineBasicMaterial>;
  private models = new Map<string, Model>();
  private things = new Map<string, Thing>();
  private batches = new Map<string, THREE.InstancedMesh[][]>();
  private settling = true;
  private sorted = { at: new THREE.Vector3(1e9, 0, 0), dir: new THREE.Vector3() };
  private shade = { at: new THREE.Vector3(1e9, 0, 0), size: 0 };
  private frame = 0;
  private last = 0;
  private slow = 0;
  private still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private watcher: ResizeObserver;
  private host: HTMLElement;

  constructor(host: HTMLElement, quality?: Quality) {
    this.host = host;
    const phone = matchMedia('(pointer: coarse)').matches || Math.min(screen.width, screen.height) < 700;
    this.quality = quality ?? (phone ? 'low' : 'high');
    this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
    this.canvas = this.renderer.domElement;
    this.canvas.style.cssText = 'display:block;width:100%;height:100%;touch-action:none;outline:none';
    host.append(this.canvas);
    this.renderer.toneMapping = THREE.AgXToneMapping;
    this.renderer.toneMappingExposure = 1.2;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.shadowMap.autoUpdate = false;

    this.scene.fog = new THREE.Fog(MIST, 15, 1830);
    this.scene.add(new THREE.HemisphereLight(SKY_LIGHT, new THREE.Color().setRGB(0.1, 0.11, 0.07), 0.47 * Math.PI * 0.8));
    this.sun.castShadow = true;
    this.sun.shadow.bias = -0.0005;
    this.scene.add(this.sun, this.sun.target);
    this.sky = this.makeSky();
    this.scene.add(this.sky);
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new THREE.Scene().add(this.makeSky())).texture;
    this.scene.environmentIntensity = 0.12;
    pmrem.dispose();

    this.ring = new THREE.LineLoop(
      new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(96 * 3), 3)),
      new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.95, depthTest: false, fog: false, toneMapped: false }),
    );
    this.ring.frustumCulled = false;
    this.ring.renderOrder = 5;
    this.ring.visible = false;
    this.scene.add(this.ring);

    this.composer = new EffectComposer(this.renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }));
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.ao = new GTAOPass(this.scene, this.camera, 1, 1);
    this.ao.updateGtaoMaterial({ radius: 2.2, distanceExponent: 1.4, thickness: 1.5, scale: 1.25, samples: 12, screenSpaceRadius: false });
    this.ao.blendIntensity = 0.9;
    this.composer.addPass(this.ao);
    this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.09, 0.55, 1.6);
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());
    this.composer.addPass(new ShaderPass(GRADE));

    this.orbit = new OrbitControls(this.camera, this.canvas);
    Object.assign(this.orbit, { enableDamping: true, dampingFactor: 0.09, minDistance: 25, maxDistance: 1300, maxPolarAngle: 1.53, enablePan: true, zoomToCursor: true, screenSpacePanning: false });
    // The film's still camera: over the water at the valley's mouth, looking up it.
    this.camera.position.set(16, 46, 47);
    this.orbit.target.set(-8, 44, -133);
    this.look(false);
    this.canvas.addEventListener('wheel', this.wheel, { capture: true, passive: false });

    this.watcher = new ResizeObserver(() => this.fit());
    this.watcher.observe(host);
    this.setQuality(this.quality);
    this.orbit.update();
    this.frame = requestAnimationFrame(this.tick);
  }

  setQuality(quality: Quality) {
    this.quality = quality;
    this.level = LEVELS[quality];
    this.ao.enabled = this.level.ao;
    this.bloom.enabled = this.level.bloom;
    this.sun.shadow.mapSize.set(this.level.shadow, this.level.shadow);
    this.sun.shadow.map?.dispose();
    this.sun.shadow.map = null;
    this.shade.size = 0;
    this.sorted.at.set(1e9, 0, 0);
    this.makeGrass();
    this.fit();
  }
  get qualityNow() {
    return this.quality;
  }

  /** With `free`, one finger or the main button turns the camera; otherwise they paint. */
  look(free: boolean) {
    this.orbit.mouseButtons = { LEFT: free ? THREE.MOUSE.ROTATE : null, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.ROTATE };
    this.orbit.touches = { ONE: free ? THREE.TOUCH.ROTATE : null, TWO: THREE.TOUCH.DOLLY_ROTATE };
  }

  /**
   * A trackpad: two fingers turn the view, with shift they slide it, and a pinch zooms. A mouse wheel
   * zooms. Nothing reaches the browser, so a sideways swipe never leaves the page.
   */
  private wheel = (e: WheelEvent) => {
    e.preventDefault();
    const legacy = (e as WheelEvent & { wheelDeltaY?: number }).wheelDeltaY ?? 0;
    const mouse = e.deltaMode !== 0 || (e.deltaX === 0 && legacy !== 0 && legacy % 120 === 0);
    if (e.ctrlKey || e.metaKey || mouse) return; // a pinch or a wheel: the camera's own zoom takes it
    e.stopImmediatePropagation();
    const offset = this.camera.position.clone().sub(this.orbit.target);
    if (e.shiftKey) {
      const reach = offset.length() * 0.0016;
      const ahead = new THREE.Vector3(-offset.x, 0, -offset.z).normalize();
      const right = new THREE.Vector3(-ahead.z, 0, ahead.x);
      const slide = right.multiplyScalar(e.deltaX * reach).addScaledVector(ahead, -e.deltaY * reach);
      this.orbit.target.add(slide);
      this.camera.position.add(slide);
    } else {
      const around = new THREE.Spherical().setFromVector3(offset);
      around.theta -= e.deltaX * 0.0035;
      around.phi = Math.min(this.orbit.maxPolarAngle, Math.max(0.12, around.phi - e.deltaY * 0.0035));
      this.camera.position.copy(this.orbit.target).add(offset.setFromSpherical(around));
    }
    this.orbit.update();
  };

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
          full.push({ geometry: o.geometry.clone().applyMatrix4(o.matrixWorld), material: (o.material as THREE.MeshStandardMaterial).clone() });
        });
        const triangles = full.reduce((n, p) => n + (p.geometry.index?.count ?? p.geometry.getAttribute('position').count) / 3, 0);
        // A pack does not say which of its models are plants. Here a plant is a model with a crown's
        // worth of detail and nothing solid about it: it moves in the wind and shades itself.
        if (!stiff && triangles >= 600) for (const part of full) this.sway(part.material as THREE.MeshStandardMaterial);
        // Far trees are drawn with fewer triangles. Small models are cheap enough as they are.
        const lods = triangles < 600 ? [full, full, full] : [full, [shell(full, 9, 16)], [shell(full, 6, 8)]];
        this.models.set(id, { lods, rigid: stiff });
      }),
    );
  }

  /** Leaves and boughs move a little in the wind; the further from the ground, the more. */
  private sway(material: THREE.MeshStandardMaterial) {
    material.onBeforeCompile = (s) => {
      s.uniforms.uTime = this.shared.uTime;
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vOwn;').replace(
        '#include <color_fragment>',
        `#include <color_fragment>
// Leaves shade each other: darker towards the trunk and towards the ground.
float open = smoothstep(.15, 2.4, length(vOwn.xz)) * .6 + smoothstep(0., 9., vOwn.y) * .4;
diffuseColor.rgb *= mix(.34, 1.08, open);`,
      ).replace(
        '#include <lights_fragment_end>',
        `#include <lights_fragment_end>
#if NUM_DIR_LIGHTS > 0
// Looking towards the sun, the outer leaves let some of it through.
float through = pow(max(-dot(normalize(vViewPosition), directionalLights[0].direction), 0.), 3.);
reflectedLight.directDiffuse += directionalLights[0].color * diffuseColor.rgb * RECIPROCAL_PI * through * open * .55;
#endif`,
      );
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uTime;\nvarying vec3 vOwn;').replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
vOwn = position;
#ifdef USE_INSTANCING
  float lift = max(transformed.y, 0.);
  float phase = instanceMatrix[3].x * .13 + instanceMatrix[3].z * .17;
  float gust = sin(uTime * 1.1 + phase) * .6 + sin(uTime * 2.7 + phase * 1.7 + transformed.y * .4) * .4;
  transformed.x += gust * lift * lift * .0011 + sin(uTime * 3.1 + transformed.z * 2. + phase) * lift * .0035;
  transformed.z += cos(uTime * .9 + phase * 1.3) * lift * lift * .0007;
#endif`,
      );
    };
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
      if (!this.things.size) this.shared.uLevel.value = low;
    }
    this.paint(built);

    const first = this.things.size === 0;
    const eye = this.camera.position;
    const kept = new Set<string>();
    for (const [name, asset, x, y, z, bearing, size] of built.instances) {
      kept.add(name);
      const old = this.things.get(name);
      const same = old?.asset === asset && Math.hypot(old.x - x, old.y - y) < 30;
      // The first time, the forest arrives as a wave moving away from the eye.
      const thing: Thing = same ? old : { asset, x, y, z, turn: 0, size, shown: 0, goal: 1, height: z, wait: first ? 0.2 + Math.hypot(x - eye.x, -y - eye.z) / 520 : 0 };
      Object.assign(thing, { x, y, height: z, turn: Math.PI - (bearing * Math.PI) / 180, size, goal: 1 });
      this.things.set(name, thing);
    }
    for (const [name, thing] of this.things) if (!kept.has(name)) thing.goal = 0;
    if (this.still) this.settle();
    this.settling = true;
  }

  private settle() {
    this.now.set(this.goal);
    this.shared.uLevel.value = this.waterGoal;
    for (const [name, t] of this.things) {
      if (!t.goal) this.things.delete(name);
      t.shown = t.goal;
      t.z = t.height;
      t.wait = 0;
    }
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
      this.shared.uColours.value[n].set(rgb[0], rgb[1], rgb[2]);
    });
    for (let n = names.length; n < 8; n++) this.shared.uColours.value[n].set(0, 0, 0);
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

  /** Makes the land, the water and their textures for a grid of this size. */
  private lay(g: Grid, start: Float32Array) {
    for (const old of [this.land, this.sea]) if (old) { this.scene.remove(old); old.geometry.dispose(); }
    this.grid = g;
    const count = g.nx * g.ny;
    this.now = Float32Array.from(start);
    this.goal = Float32Array.from(start);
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
    Object.assign(this.shared.uMarks, { value: this.marks });
    this.shared.uPosts.value.set(g.x, g.y, 1 / g.r, g.nx);
    Object.assign(this.shared.uHeight, { value: this.heightMap });
    Object.assign(this.shared.uW0, { value: this.weights[0] });
    Object.assign(this.shared.uW1, { value: this.weights[1] });
    // A post's centre is a texel's centre.
    this.shared.uGrid.value.set(g.x - g.r / 2, g.y - g.r / 2, 1 / (g.nx * g.r), 1 / (g.ny * g.r));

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
  }

  private makeGround() {
    const material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.94, metalness: 0 });
    material.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.shared);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = position;');
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>
varying vec3 vAt;
uniform sampler2D uW0, uW1, uMarks;
uniform vec3 uColours[8];
uniform vec4 uGrid;
uniform float uLevel;
${NOISE}
float relief(vec2 p, float steep) { return fbm2(p * .9) * .55 + n2(p * 3.7) * .25 + steep * n2(vec2(p.x * .35 + p.y * .2, vAt.y * 1.6)) * 1.2; }`)
        .replace('#include <color_fragment>', `#include <color_fragment>
vec2 plan = vec2(vAt.x, -vAt.z);
float steep = smoothstep(.34, .72, 1. - abs(dot(normalize(vNormal), normalize((viewMatrix * vec4(0., 1., 0., 0.)).xyz))));
// Where two materials meet, the line wanders as it does on real ground.
vec2 wander = (vec2(n2(plan * .09), n2(plan * .09 + 31.)) - .5) * 9. + (vec2(n2(plan * .43), n2(plan * .43 + 7.)) - .5) * 2.4;
vec2 uv = (plan + wander - uGrid.xy) * uGrid.zw;
vec4 a = texture2D(uW0, uv), b = texture2D(uW1, uv);
float w[8];
w[0] = a.r; w[1] = a.g; w[2] = a.b; w[3] = a.a; w[4] = b.r; w[5] = b.g; w[6] = b.b; w[7] = b.a;
vec3 paint = vec3(0.); float total = 0.;
for (int i = 0; i < 8; i++) { float k = w[i] * w[i] * (3. - 2. * w[i]); k *= k; paint += uColours[i] * k; total += k; }
paint /= max(total, 1e-4);
float grain = fbm2(plan * .55) * .6 + n2(plan * 2.9) * .25 + n2(plan * .045) * .45;
paint *= .7 + grain * .5;
// Steep ground shows its beds: darker, with streaks that follow the height.
float beds = n2(vec2(plan.x * .05 + plan.y * .03, vAt.y * .42 + n2(plan * .03) * 5.));
paint = mix(paint, paint * (.55 + beds * .55), steep);
// A road's track: gravel worn in two ruts, grass creeping in from its edges and along its crown.
float way = texture2D(uMarks, (plan - uGrid.xy) * uGrid.zw).r * ${WAY_REACH}. + (n2(plan * .7) - .5) * .7;
vec3 gravel = vec3(.47, .41, .33) * (.72 + n2(plan * 5.) * .3 + n2(plan * 17.) * .16);
gravel *= 1. - smoothstep(.5, .1, abs(way - .95)) * .22;
gravel = mix(gravel, paint, smoothstep(.5, .0, way) * smoothstep(.35, .7, n2(plan * 1.9)) * .8);
paint = mix(paint, mix(paint, gravel, .35), smoothstep(4.2, 2.2, way));
paint = mix(paint, gravel, smoothstep(2.25, 1.75, way));
// Wet at the water's edge, darker under it.
paint *= mix(1., .58, smoothstep(uLevel + 1.1, uLevel - .15, vAt.y));
diffuseColor.rgb = paint;`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec2 plan = vec2(vAt.x, -vAt.z);
  float reach = 1. - smoothstep(45., 380., length(vViewPosition));
  float steep = smoothstep(.34, .72, 1. - abs(dot(normalize(vNormal), normalize((viewMatrix * vec4(0., 1., 0., 0.)).xyz))));
  float bump = relief(plan, steep) * (.16 + steep * .5) * reach;
  vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
  vec3 r1 = cross(sy, normal), r2 = cross(normal, sx);
  float det = dot(sx, r1);
  normal = normalize(abs(det) * normal - sign(det) * (dFdx(bump) * r1 + dFdy(bump) * r2));
}`);
    };
    return material;
  }

  /**
   * Grass, where the world's `cover` field says it grows. One square of tufts follows the eye: a
   * tuft that leaves one side of the square comes back in on the other, standing on the ground there.
   */
  private makeGrass() {
    if (this.grass) { this.scene.remove(this.grass); this.grass.geometry.dispose(); this.grass.material.dispose(); this.grass = null; }
    const { tufts, span } = this.level;
    if (!tufts) return;
    // A tuft: three blades leaning out from one root. A blade is one unit tall; the shader sizes it.
    const blade: number[] = [];
    for (let b = 0; b < 3; b++) {
      const a = (b / 3) * Math.PI * 2 + 0.4, out = [Math.cos(a), Math.sin(a)], side = [-out[1], out[0]];
      const point = (t: number, half: number) => {
        const lean = 0.05 + t * t * 0.42;
        return [out[0] * lean + side[0] * half, t, out[1] * lean + side[1] * half];
      };
      const l0 = point(0, -0.075), r0 = point(0, 0.075), l1 = point(0.55, -0.05), r1 = point(0.55, 0.05), tip = point(1, 0);
      blade.push(...l0, ...r0, ...r1, ...l0, ...r1, ...l1, ...l1, ...r1, ...tip);
    }
    const geometry = new THREE.InstancedBufferGeometry();
    // The shape rides in its own attribute, so a pass that draws the scene with another material draws nothing here.
    geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(blade.length), 3));
    geometry.setAttribute('aBlade', new THREE.Float32BufferAttribute(blade, 3));
    geometry.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(blade.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    const side = Math.floor(Math.sqrt(tufts)), root = new Float32Array(side * side * 4);
    let seed = 7;
    const random = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
    for (let j = 0, k = 0; j < side; j++) for (let i = 0; i < side; i++, k += 4) {
      root[k] = ((i + random()) / side) * span;
      root[k + 1] = ((j + random()) / side) * span;
      root[k + 2] = random();
      root[k + 3] = random();
    }
    geometry.setAttribute('aRoot', new THREE.InstancedBufferAttribute(root, 4));
    geometry.instanceCount = side * side;
    this.shared.uSpan.value = span;

    const material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.82, metalness: 0, side: THREE.DoubleSide });
    material.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.shared);
      s.vertexShader = s.vertexShader
        .replace('#include <common>', `#include <common>
attribute vec3 aBlade;
attribute vec4 aRoot;
uniform sampler2D uHeight, uMarks, uW0, uW1;
uniform vec3 uColours[8];
uniform vec4 uGrid, uPosts;
uniform vec3 uFocus, uEye;
uniform float uSpan, uLevel, uTime;
varying vec3 vTint;
${NOISE}
float post(ivec2 p) { return texelFetch(uHeight, p, 0).r; }`)
        .replace('#include <begin_vertex>', `
vec2 from = mod(aRoot.xy - uFocus.xz + uSpan * .5, uSpan) - uSpan * .5;
vec2 at = uFocus.xz + from;
vec2 plan = vec2(at.x, -at.y);
vec2 uv = (plan - uGrid.xy) * uGrid.zw;
// The ground exactly as its triangles draw it, so a root is neither buried nor in the air.
vec2 cell = clamp((plan - uPosts.xy) * uPosts.z, vec2(0.), vec2(textureSize(uHeight, 0)) - 1.001);
ivec2 c = ivec2(cell); vec2 f = fract(cell);
float ha = post(c), hb = post(c + ivec2(1, 0)), hc = post(c + ivec2(0, 1)), hd = post(c + ivec2(1, 1));
float ground = f.x > f.y ? ha + (hb - ha) * f.x + (hd - hb) * f.y : ha + (hc - ha) * f.y + (hd - hc) * f.x;
float inside = step(0., uv.x) * step(uv.x, 1.) * step(0., uv.y) * step(uv.y, 1.);
float cover = texture2D(uMarks, uv).g;
float away = distance(uEye, vec3(at.x, ground, at.y));
// Thicker cover keeps more of the tufts; far ones shrink away before the square's edge.
float size = (.42 + .5 * aRoot.w) * step(aRoot.z, cover * 1.15 - .08) * step(uLevel + .2, ground) * inside;
size *= (1. - smoothstep(.72, .98, length(from) / (uSpan * .5))) * (1. - smoothstep(95., 150., away));
float turn = aRoot.w * 6.2832;
vec3 shape = vec3(aBlade.x * cos(turn) - aBlade.z * sin(turn), aBlade.y, aBlade.x * sin(turn) + aBlade.z * cos(turn));
// From further off a blade is drawn wider, so it does not fall between pixels.
shape.xz *= 1. + away * .028;
float gust = sin(uTime * 1.3 + at.x * .21 + at.y * .17) * .6 + sin(uTime * 3.4 + at.x * 1.1 - at.y * .7) * .3 + sin(uTime * .5 - at.x * .04 + at.y * .05);
vec3 transformed = vec3(at.x, ground - .05, at.y) + (shape + vec3(gust, 0., gust * .45) * aBlade.y * aBlade.y * .13) * size;
// The colour of the ground it stands on, darker at the root where blades shade each other.
vec4 wa = texture2D(uW0, uv), wb = texture2D(uW1, uv);
float w[8];
w[0] = wa.r; w[1] = wa.g; w[2] = wa.b; w[3] = wa.a; w[4] = wb.r; w[5] = wb.g; w[6] = wb.b; w[7] = wb.a;
vec3 paint = vec3(0.); float total = 0.;
for (int i = 0; i < 8; i++) { float k = w[i] * w[i] * (3. - 2. * w[i]); k *= k; paint += uColours[i] * k; total += k; }
paint = paint / max(total, 1e-4) * (.72 + fbm2(plan * .55) * .3 + n2(plan * .045) * .22);
vec3 tip = mix(vec3(1.25, 1.42, .9), vec3(1.7, 1.5, .8), smoothstep(.6, 1., aRoot.z));
vTint = paint * mix(vec3(.62), tip, aBlade.y);`);
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vTint;')
        .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = vTint;')
        // Lit as the ground under it is, whichever way a blade faces.
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize((viewMatrix * vec4(0., 1., 0., 0.)).xyz);');
    };
    this.grass = new THREE.Mesh(geometry, material);
    this.grass.frustumCulled = false;
    this.grass.receiveShadow = true;
    this.scene.add(this.grass);
  }

  /** The water: its colour comes from the compiled depth, as in the film. */
  private makeSea(g: Grid) {
    const material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.16, metalness: 0, transparent: true });
    material.envMapIntensity = 5;
    material.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.shared);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;\nuniform float uLevel;').replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed.y = uLevel;\nvAt = vec3(position.x, uLevel, position.z);');
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>
varying vec3 vAt;
uniform sampler2D uHeight;
uniform vec4 uGrid;
uniform float uLevel, uTime;
${NOISE}
float chop(vec2 p) { return fbm2(p * vec2(.25, 1.11) * 1.26 + vec2(uTime * .11, uTime * .23)) * .6 + fbm2(p * vec2(.9, .5) * .7 - vec2(uTime * .17, 0.)) * .4; }
vec3 ramp(float f) {
  vec3 c = mix(vec3(.92, .99, 1.), vec3(.82, .96, .9), smoothstep(0., .31, f));
  c = mix(c, vec3(.065, .62, .52), smoothstep(.31, .42, f));
  c = mix(c, vec3(.017, .29, .34), smoothstep(.42, .8, f));
  return mix(c, vec3(.002, .075, .16), smoothstep(.8, 1., f));
}`)
        .replace('#include <color_fragment>', `#include <color_fragment>
vec2 plan = vec2(vAt.x, -vAt.z);
vec2 uv = (plan - uGrid.xy) * uGrid.zw;
float inside = step(0., uv.x) * step(uv.x, 1.) * step(0., uv.y) * step(uv.y, 1.);
float deep = mix(5., uLevel - texture2D(uHeight, clamp(uv, .002, .998)).r, inside);
float away = length(vViewPosition);
// Far off, the ripples are smaller than a pixel: use what they average to.
float ripple = mix(chop(plan), .5, smoothstep(30., 260., away));
// A wash that runs up the shore and back.
float wash = sin(deep * 9. - uTime * 1.2 + n2(plan * .12) * 6.) * .5 + .5;
float f = .2 + deep * .13 + (ripple - .5) * .2;
vec3 water = ramp(f);
float foam = smoothstep(.32, .02, deep) * (.55 + wash * .45);
diffuseColor.rgb = mix(water, vec3(.92, .99, 1.), foam);
diffuseColor.a = smoothstep(-.04, .04, deep) * clamp(.62 + deep * .5 + foam, 0., 1.);`)
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec2 plan = vec2(vAt.x, -vAt.z);
  float e = .35;
  float c = chop(plan);
  vec2 tilt = vec2(chop(plan + vec2(e, 0.)) - c, chop(plan + vec2(0., e)) - c) / e;
  float calm = 1. - smoothstep(25., 240., length(vViewPosition)) * .85;
  normal = normalize((viewMatrix * vec4(-tilt.x * .32 * calm, 1., tilt.y * .32 * calm, 0.)).xyz);
}`)
        .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
// Far water is many small waves in one pixel: its shine is wider and weaker.
roughnessFactor = mix(.16, .42, smoothstep(30., 420., length(vViewPosition)));`)
        .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
{
  // The sun on the water is a scatter of glints off the waves that face it, not one white sheet.
  vec2 plan = vec2(vAt.x, -vAt.z);
  float glint = smoothstep(.52, .8, n2(plan * 1.7 + vec2(uTime * .9, -uTime * .6)) * .6 + n2(plan * .31 - uTime * .12) * .4);
  reflectedLight.directSpecular = min(reflectedLight.directSpecular * (.05 + glint * .5), vec3(5.));
}`);
    };
    const width = (g.nx - 1) * g.r, depth = (g.ny - 1) * g.r;
    // One flat sheet, far wider than the grid; the shader lifts it to the water level.
    const sea = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000).rotateX(-Math.PI / 2).translate(g.x + width / 2, 0, -(g.y + depth / 2)), material);
    sea.receiveShadow = true;
    sea.frustumCulled = false;
    return sea;
  }

  private makeSky() {
    const material = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      depthTest: false,
      fog: false,
      uniforms: { uSun: { value: SUN }, uSunColour: { value: SUN_COLOUR }, uHorizon: { value: HORIZON }, uZenith: { value: ZENITH } },
      vertexShader: 'varying vec3 vDir;\nvoid main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); gl_Position.z = gl_Position.w; }',
      fragmentShader: `varying vec3 vDir;
uniform vec3 uSun, uSunColour, uHorizon, uZenith;
void main() {
  vec3 d = normalize(vDir);
  vec3 c = mix(uHorizon, uZenith, clamp(d.y / .43, 0., 1.));
  float near = max(dot(d, uSun), 0.);
  c += uSunColour * (pow(near, 7.) * .28 + pow(near, 90.) * 1.3 + smoothstep(.9994, .9997, near) * 18.);
  gl_FragColor = vec4(c, 1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,
    });
    const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), material);
    sky.frustumCulled = false;
    sky.renderOrder = -10;
    return sky;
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
    return Math.max(this.shared.uLevel.value, this.heightAt(x, y));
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
      const a = (i / p.count) * Math.PI * 2;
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
    const groups = new Map<string, Thing[][]>();
    for (const t of this.things.values()) {
      const dx = t.x - eye.x, dz = -t.y - eye.z, far = Math.hypot(dx, dz, t.z - eye.y);
      // Behind the eye and too far to throw a shadow into view: not drawn.
      if (dx * ahead.x + dz * ahead.z < -90 && far > 140) continue;
      const lists = groups.get(t.asset) ?? groups.set(t.asset, [[], [], []]).get(t.asset)!;
      lists[far < near * t.size ? 0 : far < mid * t.size ? 1 : 2].push(t);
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
          const grow = t.shown * t.shown * (3 - 2 * t.shown);
          m.compose(at.set(t.x, t.z, -t.y), q.setFromAxisAngle(up, t.turn), s.setScalar(Math.max(1e-4, t.size * grow)));
          for (const mesh of meshes) mesh.setMatrixAt(i, m);
        });
        for (const mesh of meshes) { mesh.count = list.length; mesh.instanceMatrix.needsUpdate = true; }
      });
    }
    this.renderer.shadowMap.needsUpdate = true;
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
    this.renderer.shadowMap.needsUpdate = true;
  }

  private tick = (time: number) => {
    this.frame = requestAnimationFrame(this.tick);
    const dt = Math.min(0.05, (time - this.last) / 1000 || 0);
    // Too slow for this machine: step the quality down, once it is clear it is not a hiccup.
    if (this.last && !this.settling && this.quality !== 'low') {
      this.slow = time - this.last > 30 ? this.slow + 1 : Math.max(0, this.slow - 2);
      if (this.slow > 90) { this.slow = 0; this.setQuality(this.quality === 'high' ? 'medium' : 'low'); }
    }
    this.last = time;
    this.orbit.update();
    if (!this.grid) return;
    // The eye stays above the ground.
    const floor = this.surfaceAt(this.camera.position.x, -this.camera.position.z) + 2.5;
    if (this.camera.position.y < floor) this.camera.position.y = floor;

    if (this.settling) {
      const k = 1 - Math.exp(-dt * 12);
      let left = 0;
      for (let i = 0; i < this.now.length; i++) {
        const d = this.goal[i] - this.now[i];
        this.now[i] += d * k;
        if (d > left || -d > left) left = Math.abs(d);
      }
      const rise = this.waterGoal - this.shared.uLevel.value;
      this.shared.uLevel.value += rise * k;
      let busy = left > 0.01 || Math.abs(rise) > 0.005;
      for (const [name, t] of this.things) {
        t.z += (t.height - t.z) * k;
        if (t.wait > 0) { t.wait -= dt; busy = true; continue; }
        if (t.shown !== t.goal) {
          busy = true;
          t.shown = t.goal ? Math.min(1, t.shown + dt * 2.6) : Math.max(0, t.shown - dt * 5);
          if (!t.shown && !t.goal) this.things.delete(name);
        }
      }
      if (!busy) { this.settle(); this.settling = false; }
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
      const reach = this.shared.uSpan.value * 0.4;
      this.shared.uFocus.value.set(eye.x + ahead.x * reach, 0, eye.z + ahead.z * reach);
      this.shared.uEye.value.copy(eye);
      this.grass.visible = eye.y - this.surfaceAt(eye.x, -eye.z) < 170;
    }
    if (!this.still) this.shared.uTime.value = time / 1000;
    this.drawRing();
    this.sky.position.copy(this.camera.position);
    this.sky.scale.setScalar(4000);
    this.composer.render(dt);
  };

  /** Runs the scene forward without waiting for the screen: for checks, and for a page that is not in view. */
  advance(seconds: number) {
    cancelAnimationFrame(this.frame);
    for (let t = 0; t < seconds; t += 1 / 30) {
      this.tick(this.last + 1000 / 30);
      this.slow = 0;
      cancelAnimationFrame(this.frame);
    }
    this.frame = requestAnimationFrame(this.tick);
  }

  private fit() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    const pixels = Math.min(devicePixelRatio, this.level.pixels);
    this.renderer.setPixelRatio(pixels);
    this.renderer.setSize(w, h, false);
    this.composer.setPixelRatio(pixels);
    this.composer.setSize(w, h);
    for (const target of [this.composer.renderTarget1, this.composer.renderTarget2]) {
      if (target.samples !== this.level.samples) { target.samples = this.level.samples; target.dispose(); }
    }
    this.camera.aspect = w / h;
    // The film's lens across a wide frame; a tall frame keeps its width of view.
    this.camera.fov = Math.min(62, (2 * Math.atan(Math.tan((63.6 * Math.PI) / 360) / Math.max(w / h, 0.9)) * 180) / Math.PI);
    this.camera.updateProjectionMatrix();
  }

  dispose() {
    cancelAnimationFrame(this.frame);
    this.canvas.removeEventListener('wheel', this.wheel, { capture: true });
    this.watcher.disconnect();
    this.orbit.dispose();
    this.composer.dispose();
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

// The last step: a little more contrast and colour than the tone curve gives, and darker corners.
const GRADE = {
  uniforms: { tDiffuse: { value: null } },
  vertexShader: 'varying vec2 vUv;\nvoid main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: `uniform sampler2D tDiffuse;
varying vec2 vUv;
void main() {
  vec3 c = texture2D(tDiffuse, vUv).rgb;
  c = mix(c, c * c * (3. - 2. * c), .62);
  float grey = dot(c, vec3(.2126, .7152, .0722));
  c = mix(vec3(grey), c, 1.2);
  vec2 q = vUv - .5;
  c *= 1. - dot(q, q) * .42;
  gl_FragColor = vec4(c, 1.);
}`,
};
