import * as THREE from 'three/webgpu';
import { cameraPosition, cos, distance, dot, float, hash, instanceIndex, length, materialColor, max, mix, normalView, normalize, positionGeometry, positionLocal, positionWorld, pow, sin, smoothstep, transformNormalToView, uniform, vec2, vec3, vec4, vertexColor } from 'three/tsl';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MIST, SKY_LIGHT, SUN, SUN_COLOUR, SUN_POWER, fbm2, film, n2, rgb, sky, trackpad, tuft, xyz, type V } from './look';

// Shows one tree as via's generator wrote it (a glTF file), standing in a meadow under the same
// light as the valley. The tree's shape, leaves, colours and textures are the generator's. This
// file adds what a reader adds: wind, the shade inside a crown, and light through the leaves.

const MEADOW = new THREE.Color().setRGB(0.1, 0.25, 0.05); // a lusher meadow than the valley's, under the same warm sun
const DRY = new THREE.Color().setRGB(0.2, 0.25, 0.07);
const REACH = 38; // metres of grass round the tree

export class TreeView {
  readonly canvas: HTMLCanvasElement;
  private renderer: THREE.WebGPURenderer;
  private pipeline: THREE.RenderPipeline;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(30, 1, 0.3, 6000);
  private sun = new THREE.DirectionalLight(SUN_COLOUR, SUN_POWER);
  private dome = sky();
  private orbit: OrbitControls;
  private tree: THREE.Group | null = null;
  private time = uniform(0);
  private crown = uniform(new THREE.Vector4(0, 4, 0, 3)); // the crown's middle, and its reach
  private height = 0;
  private last = 0;
  private started = false;
  private gone = false;
  private lite = matchMedia('(pointer: coarse)').matches || Math.min(screen.width, screen.height) < 700;
  private still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private watcher: ResizeObserver;
  private host: HTMLElement;
  private untrack: () => void;

  constructor(host: HTMLElement) {
    this.host = host;
    // `?webgl` in the address draws with WebGL 2, as a browser without WebGPU does: for checking that path.
    this.renderer = new THREE.WebGPURenderer({ antialias: false, powerPreference: 'high-performance', forceWebGL: new URLSearchParams(location.search).has('webgl') });
    this.canvas = this.renderer.domElement;
    this.canvas.style.cssText = 'display:block;width:100%;height:100%;touch-action:none;outline:none;cursor:grab';
    host.append(this.canvas);
    this.renderer.toneMapping = THREE.AgXToneMapping;
    this.renderer.toneMappingExposure = 1.2;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFShadowMap;

    this.scene.fog = new THREE.Fog(MIST, 40, 2600);
    this.scene.add(new THREE.HemisphereLight(SKY_LIGHT, new THREE.Color().setRGB(0.12, 0.15, 0.06), 0.47 * Math.PI * 0.8));
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.setScalar(this.lite ? 2048 : 4096);
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.03;
    this.sun.shadow.radius = 2.5;
    this.scene.add(this.sun, this.sun.target, this.dome, this.makeGround(), this.makeGrass(), this.makeHills());
    this.pipeline = film(this.renderer, this.scene, this.camera, { samples: 4, shade: false, glow: true });
    // The sky also lights the scene a little from every side, once the browser has given a device to draw with.
    void this.renderer.init().then(() => {
      if (this.gone) return;
      const pmrem = new THREE.PMREMGenerator(this.renderer);
      this.scene.environment = pmrem.fromScene(new THREE.Scene().add(sky())).texture;
      this.scene.environmentIntensity = 0.18;
      pmrem.dispose();
    });

    this.orbit = new OrbitControls(this.camera, this.canvas);
    Object.assign(this.orbit, { enableDamping: true, dampingFactor: 0.09, enablePan: false, maxPolarAngle: 1.55, autoRotate: !this.still, autoRotateSpeed: 0.55 });
    const touched = () => (this.orbit.autoRotate = false);
    this.canvas.addEventListener('pointerdown', touched);
    this.untrack = trackpad(this.canvas, this.camera, this.orbit, touched);
    this.stand(7, true);

    this.watcher = new ResizeObserver(() => this.fit());
    this.watcher.observe(host);
    this.fit();
    void this.renderer.setAnimationLoop(this.tick);
  }

  /** Which way of drawing the browser gave: WebGPU, or WebGL 2 where it has none. Known once the first frame is drawn. */
  get drawnWith() {
    return (this.renderer.backend as { isWebGPUBackend?: boolean }).isWebGPUBackend ? 'WebGPU' : 'WebGL 2';
  }

  /** Shows a tree from the generator's file. Returns how many triangles it has. */
  async show(glb: ArrayBuffer) {
    const { scene } = await new GLTFLoader().parseAsync(glb, '');
    scene.updateMatrixWorld(true);
    const crown = new THREE.Box3(), all = new THREE.Box3();
    let triangles = 0;
    scene.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const from = o.material as THREE.MeshStandardMaterial;
      // The generator says what each part is: wood, or one of its foliage looks.
      const leafy = String(o.geometry.userData.feature ?? from.name).includes('foliage');
      o.geometry.computeBoundingBox();
      all.union(o.geometry.boundingBox!);
      if (leafy) crown.union(o.geometry.boundingBox!);
      triangles += (o.geometry.index?.count ?? o.geometry.getAttribute('position').count) / 3;
      o.material = this.dress(from, leafy, o.geometry.hasAttribute('color'));
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
    });
    if (crown.isEmpty()) crown.copy(all);
    const middle = crown.getCenter(new THREE.Vector3());
    this.crown.value.set(middle.x, middle.y, middle.z, crown.getSize(new THREE.Vector3()).length() / 2);

    if (this.tree) {
      this.scene.remove(this.tree);
      this.tree.traverse((o) => {
        if (!(o instanceof THREE.Mesh)) return;
        o.geometry.dispose();
        const m = o.material as THREE.MeshStandardNodeMaterial;
        m.map?.dispose();
        m.normalMap?.dispose();
        m.dispose();
      });
    }
    this.tree = scene;
    this.scene.add(scene);
    this.stand(all.max.y, false);
    return Math.round(triangles);
  }

  /** The generator's material, with wind, the shade inside the crown, and light through the leaves. */
  private dress(from: THREE.MeshStandardMaterial, leafy: boolean, tinted: boolean) {
    const m = new THREE.MeshStandardNodeMaterial();
    m.name = from.name;
    m.color.copy(from.color);
    m.map = from.map;
    m.normalMap = from.normalMap;
    m.normalScale.copy(from.normalScale);
    m.roughness = from.roughness;
    m.metalness = from.metalness;
    m.vertexColors = from.vertexColors;
    m.alphaTest = from.alphaTest;
    m.side = from.side;
    for (const map of [m.map, m.normalMap]) if (map) map.anisotropy = 8;

    // The whole tree leans with the wind, more the higher and the further out; wood and leaf alike.
    const p = positionGeometry, t = this.time;
    const lift = max(p.y, 0), out = length(p.xz);
    const slow = sin(t.mul(0.9).add(p.y.mul(0.12))).mul(0.6).add(sin(t.mul(1.7).add(1.3)).mul(0.4));
    const lean = vec2(slow, cos(t.mul(0.7)).mul(0.5)).mul(lift.mul(lift).mul(0.0007).add(out.mul(out).mul(0.0018)));
    let moved: V = positionLocal.add(vec3(lean.x, 0, lean.y));
    if (leafy) {
      const flutter = vec3(sin(t.mul(3.1).add(p.x.mul(2.3)).add(p.z.mul(1.7))), sin(t.mul(2.7).add(p.x.mul(1.9))).mul(0.6), cos(t.mul(2.9).add(p.z.mul(2.1)).add(p.y)));
      moved = moved.add(flutter.mul(0.011));
    }
    m.positionNode = moved;
    if (!leafy) return m;

    m.side = m.shadowSide = THREE.DoubleSide;
    m.alphaToCoverage = m.alphaTest > 0; // a cut-out leaf keeps a soft edge
    const middle = this.crown.xyz, reach = this.crown.w;
    // Leaves shade each other: the crown is darker towards its middle.
    const open = smoothstep(0.25, 1, distance(p, middle).div(reach));
    const base: V = vec4(materialColor as V); // the colour times the leaf texture, with its cut-out
    const shaded: V = base.rgb.mul(open.mul(0.64).add(0.46));
    m.colorNode = vec4(shaded, base.a);
    // A crown is lit as one round mass more than as so many flat leaves.
    m.normalNode = normalize(mix(normalView, transformNormalToView(normalize(p.sub(middle))), 0.5));
    // Looking towards the sun, the outer leaves let some of it through.
    const through = pow(max(dot(normalize(positionWorld.sub(cameraPosition)), xyz(SUN)), 0), 2.5);
    const leaf: V = tinted ? shaded.mul(vertexColor().rgb) : shaded;
    m.emissiveNode = leaf.mul(rgb(SUN_COLOUR)).mul(vec3(1.05, 1.1, 0.6)).mul(through.mul(open).mul((SUN_POWER / Math.PI) * 0.5));
    return m;
  }

  /** Puts the eye and the sun's shadow where a tree this tall needs them. */
  private stand(height: number, first: boolean) {
    const before = this.height || height;
    this.height = height;
    const target = new THREE.Vector3(0, height * 0.5, 0);
    if (first) {
      this.camera.position.copy(target).add(new THREE.Vector3(0.42, 0.13, 1).normalize().multiplyScalar(height * 2.5));
    } else {
      // Keep the angle the visitor chose; step back or forward by how much the tree changed.
      const offset = this.camera.position.clone().sub(this.orbit.target).multiplyScalar(height / before);
      this.camera.position.copy(target).add(offset);
    }
    this.orbit.target.copy(target);
    Object.assign(this.orbit, { minDistance: height * 0.5, maxDistance: height * 7 });
    this.orbit.update();
    const size = height * 1.25;
    this.sun.target.position.copy(target);
    this.sun.position.copy(target).addScaledVector(SUN, 200);
    Object.assign(this.sun.shadow.camera, { left: -size, right: size, top: size, bottom: -size, near: 100, far: 320 });
    this.sun.shadow.camera.updateProjectionMatrix();
    this.sun.target.updateMatrixWorld();
  }

  /** The meadow's colour at a place: greener and drier patches. */
  private meadow(plan: V): V {
    return mix(rgb(MEADOW), rgb(DRY), smoothstep(0.45, 0.8, n2(plan.mul(0.021).add(9))).mul(0.6));
  }

  private makeGround() {
    const material = new THREE.MeshStandardNodeMaterial({ roughness: 0.94, metalness: 0 });
    const plan = positionWorld.xz;
    const grain = fbm2(plan.mul(0.55)).mul(0.6).add(n2(plan.mul(2.9)).mul(0.25)).add(n2(plan.mul(0.045)).mul(0.45));
    // Bare, darker ground close round the trunk, where little grows.
    const bare = mix(0.62, 1, smoothstep(0.2, 2.6, length(plan).add(n2(plan.mul(1.3)).sub(0.5).mul(1.2))));
    material.colorNode = this.meadow(plan).mul(grain.mul(0.5).add(0.7)).mul(bare);
    const ground = new THREE.Mesh(new THREE.CircleGeometry(4000, 96).rotateX(-Math.PI / 2), material);
    ground.receiveShadow = true;
    return ground;
  }

  /** Far hills round the meadow, so the tree stands in a place and not on a plate. */
  private makeHills() {
    const position: number[] = [], colour: number[] = [], index: number[] = [];
    const wave = (a: number, k: number, seed: number) => Math.sin(a * k + seed) * 0.5 + 0.5;
    const rings = [
      { far: 700, top: 46, tint: [0.1, 0.17, 0.07] },
      { far: 1250, top: 120, tint: [0.11, 0.15, 0.09] },
      { far: 2300, top: 330, tint: [0.16, 0.17, 0.15] },
    ];
    const steps = 360;
    rings.forEach(({ far, top, tint }, r) => {
      const base = position.length / 3;
      for (let i = 0; i <= steps; i++) {
        const a = (i / steps) * Math.PI * 2;
        const rise = top * (0.25 + 0.75 * (wave(a, 3, r * 2.1) * 0.5 + wave(a, 7, r * 5.3 + 1) * 0.3 + wave(a, 17, r * 9.7) * 0.14 + wave(a, 41, r) * 0.06));
        position.push(Math.cos(a) * far, -2, Math.sin(a) * far, Math.cos(a) * far * 1.05, rise, Math.sin(a) * far * 1.05);
        colour.push(...tint, ...tint.map((c) => c * 1.25));
        if (i < steps) index.push(base + i * 2, base + i * 2 + 1, base + i * 2 + 2, base + i * 2 + 2, base + i * 2 + 1, base + i * 2 + 3);
      }
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
    geometry.setAttribute('color', new THREE.Float32BufferAttribute(colour, 3));
    geometry.setIndex(index);
    geometry.computeVertexNormals();
    return new THREE.Mesh(geometry, new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 1, metalness: 0, side: THREE.DoubleSide }));
  }

  /** Grass round the tree: thick near it, thinning to nothing where the meadow is only colour. */
  private makeGrass() {
    const count = this.lite ? 26_000 : 120_000;
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(tuft(), 3));
    geometry.instanceCount = count;
    const material = new THREE.MeshStandardNodeMaterial({ roughness: 0.82, metalness: 0, side: THREE.DoubleSide });

    // Where each tuft stands comes from its number alone: no list of places is kept.
    const pick = (n: number): V => hash(instanceIndex.add(n * count));
    const far = float(0.3).add(pow(pick(0), 0.72).mul(REACH)), round = pick(1).mul(Math.PI * 2);
    const at = vec2(cos(round), sin(round)).mul(far);
    const kind = pick(2), turn = pick(3).mul(Math.PI * 2);
    const blade = positionGeometry, t = this.time;
    const away = distance(cameraPosition, vec3(at.x, 0, at.y));
    const size = pick(4).mul(0.42).add(0.3).mul(float(1).sub(smoothstep(0.7, 1, far.div(REACH)))).mul(smoothstep(0.3, 1.6, far.add(kind)));
    // From further off a blade is drawn wider, so it does not fall between pixels.
    const wide = away.mul(0.03).add(1);
    const shape = vec3(blade.x.mul(cos(turn)).sub(blade.z.mul(sin(turn))).mul(wide), blade.y, blade.x.mul(sin(turn)).add(blade.z.mul(cos(turn))).mul(wide));
    const gust = sin(t.mul(1.3).add(at.x.mul(0.21)).add(at.y.mul(0.17))).mul(0.6).add(sin(t.mul(3.4).add(at.x.mul(1.1)).sub(at.y.mul(0.7))).mul(0.3)).add(sin(t.mul(0.5).sub(at.x.mul(0.04)).add(at.y.mul(0.05))));
    const bend = vec3(gust, 0, gust.mul(0.45)).mul(blade.y.mul(blade.y).mul(0.13));
    material.positionNode = vec3(at.x, -0.03, at.y).add(shape.add(bend).mul(size));
    // The colour of the ground it stands on, darker at the root where blades shade each other.
    const paint = this.meadow(at).mul(fbm2(at.mul(0.55)).mul(0.3).add(n2(at.mul(0.045)).mul(0.22)).add(0.72));
    const tip = mix(vec3(1.02, 1.3, 0.78), vec3(1.42, 1.34, 0.72), smoothstep(0.68, 1, kind));
    material.colorNode = paint.mul(mix(vec3(0.5), tip, blade.y)).toVertexStage(); // worked out once a corner, not once a pixel
    // Lit as the ground under it is, whichever way a blade faces.
    material.normalNode = transformNormalToView(vec3(0, 1, 0));
    const grass = new THREE.Mesh(geometry, material);
    grass.frustumCulled = false;
    grass.receiveShadow = true;
    return grass;
  }

  private tick = (time: number) => {
    this.started = true;
    const dt = Math.max(0, Math.min(0.05, (time - this.last) / 1000 || 0));
    this.last = time;
    this.orbit.update(dt);
    if (!this.still) this.time.value = time / 1000;
    this.dome.position.copy(this.camera.position);
    this.dome.scale.setScalar(3000);
    this.pipeline.render();
  };

  /** Runs the scene forward without waiting for the screen: for checks, and for a page that is not in view. */
  advance(seconds: number) {
    if (!this.started) return;
    for (let t = 0; t < seconds; t += 1 / 30) this.tick(this.last + 1000 / 30);
    this.last = performance.now();
  }

  private fit() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, this.lite ? 1.5 : 2));
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    // A tall, narrow frame steps back so the crown still fits across it.
    this.camera.fov = w >= h ? 30 : Math.min(58, (2 * Math.atan(Math.tan((30 * Math.PI) / 360) * Math.min(h / w, 2.2)) * 180) / Math.PI);
    this.camera.updateProjectionMatrix();
  }

  dispose() {
    this.gone = true;
    void this.renderer.setAnimationLoop(null);
    this.untrack();
    this.watcher.disconnect();
    this.orbit.dispose();
    this.pipeline.dispose();
    this.renderer.dispose();
    this.canvas.remove();
  }
}
