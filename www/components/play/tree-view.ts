import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { GRADE, MIST, NOISE, SKY_LIGHT, SUN, SUN_COLOUR, sky, trackpad, tuft } from './look';

// Shows one tree as via's generator wrote it (a glTF file), standing in a meadow under the same
// light as the valley. The tree's shape, leaves, colours and textures are the generator's. This
// file adds what a reader adds: wind, the shade inside a crown, and light through the leaves.

const MEADOW = new THREE.Color().setRGB(0.1, 0.25, 0.05); // a lusher meadow than the valley's, under the same warm sun
const REACH = 38; // metres of grass round the tree

export class TreeView {
  readonly canvas: HTMLCanvasElement;
  private renderer: THREE.WebGLRenderer;
  private composer: EffectComposer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(30, 1, 0.3, 6000);
  private sun = new THREE.DirectionalLight(SUN_COLOUR, 8.7);
  private dome = sky();
  private orbit: OrbitControls;
  private tree: THREE.Group | null = null;
  private shared = { uTime: { value: 0 }, uCrown: { value: new THREE.Vector4(0, 4, 0, 3) } };
  private height = 0;
  private frame = 0;
  private last = 0;
  private lite = matchMedia('(pointer: coarse)').matches || Math.min(screen.width, screen.height) < 700;
  private still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private watcher: ResizeObserver;
  private host: HTMLElement;
  private untrack: () => void;

  constructor(host: HTMLElement) {
    this.host = host;
    this.renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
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
    this.scene.add(this.sun, this.sun.target, this.dome);
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new THREE.Scene().add(sky())).texture;
    this.scene.environmentIntensity = 0.18;
    pmrem.dispose();
    this.scene.add(this.makeGround(), this.makeGrass(), this.makeHills());

    this.composer = new EffectComposer(this.renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }));
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.composer.addPass(new UnrealBloomPass(new THREE.Vector2(256, 256), 0.09, 0.55, 1.6));
    this.composer.addPass(new OutputPass());
    this.composer.addPass(new ShaderPass(GRADE));

    this.orbit = new OrbitControls(this.camera, this.canvas);
    Object.assign(this.orbit, { enableDamping: true, dampingFactor: 0.09, enablePan: false, maxPolarAngle: 1.55, autoRotate: !this.still, autoRotateSpeed: 0.55 });
    const touched = () => (this.orbit.autoRotate = false);
    this.canvas.addEventListener('pointerdown', touched);
    this.untrack = trackpad(this.canvas, this.camera, this.orbit, touched);
    this.stand(7, true);

    this.watcher = new ResizeObserver(() => this.fit());
    this.watcher.observe(host);
    this.fit();
    this.frame = requestAnimationFrame(this.tick);
  }

  /** Shows a tree from the generator's file. Returns how many triangles it has. */
  async show(glb: ArrayBuffer) {
    const { scene } = await new GLTFLoader().parseAsync(glb, '');
    scene.updateMatrixWorld(true);
    const crown = new THREE.Box3(), all = new THREE.Box3();
    const sharp = this.renderer.capabilities.getMaxAnisotropy();
    let triangles = 0;
    scene.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const material = o.material as THREE.MeshStandardMaterial;
      // The generator says what each part is: wood, or one of its foliage looks.
      const leafy = String(o.geometry.userData.feature ?? material.name).includes('foliage');
      o.geometry.computeBoundingBox();
      all.union(o.geometry.boundingBox!);
      if (leafy) crown.union(o.geometry.boundingBox!);
      triangles += (o.geometry.index?.count ?? o.geometry.getAttribute('position').count) / 3;
      for (const map of [material.map, material.normalMap]) if (map) map.anisotropy = sharp;
      if (leafy) {
        material.side = material.shadowSide = THREE.DoubleSide;
        if (material.alphaTest > 0) material.alphaToCoverage = true; // a cut-out leaf keeps a soft edge
      }
      this.dress(material, leafy);
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
    });
    if (crown.isEmpty()) crown.copy(all);
    const middle = crown.getCenter(new THREE.Vector3());
    this.shared.uCrown.value.set(middle.x, middle.y, middle.z, crown.getSize(new THREE.Vector3()).length() / 2);

    if (this.tree) {
      this.scene.remove(this.tree);
      this.tree.traverse((o) => {
        if (!(o instanceof THREE.Mesh)) return;
        o.geometry.dispose();
        const m = o.material as THREE.MeshStandardMaterial;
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

  /** Wind, the shade inside the crown, and light through the leaves. */
  private dress(material: THREE.MeshStandardMaterial, leafy: boolean) {
    material.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.shared);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uTime;\nvarying vec3 vOwn;').replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
vOwn = position;
{
  // The whole tree leans with the wind, more the higher and the further out; wood and leaf alike.
  float lift = max(position.y, 0.), out_ = length(position.xz);
  float slow = sin(uTime * .9 + position.y * .12) * .6 + sin(uTime * 1.7 + 1.3) * .4;
  transformed.xz += vec2(slow, cos(uTime * .7) * .5) * (lift * lift * .0007 + out_ * out_ * .0018);
  ${leafy ? 'transformed += vec3(sin(uTime * 3.1 + position.x * 2.3 + position.z * 1.7), sin(uTime * 2.7 + position.x * 1.9) * .6, cos(uTime * 2.9 + position.z * 2.1 + position.y)) * .011;' : ''}
}`,
      );
      if (!leafy) return;
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vOwn;\nuniform vec4 uCrown;')
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
// Leaves shade each other: the crown is darker towards its middle.
float open = smoothstep(.25, 1., distance(vOwn, uCrown.xyz) / uCrown.w);
diffuseColor.rgb *= mix(.46, 1.1, open);`,
        )
        .replace(
          '#include <normal_fragment_maps>',
          `#include <normal_fragment_maps>
// A crown is lit as one round mass more than as so many flat leaves.
normal = normalize(mix(normal, normalize((viewMatrix * vec4(normalize(vOwn - uCrown.xyz), 0.)).xyz), .5));`,
        )
        .replace(
          '#include <lights_fragment_end>',
          `#include <lights_fragment_end>
#if NUM_DIR_LIGHTS > 0
// Looking towards the sun, the outer leaves let some of it through.
float through = pow(max(-dot(normalize(vViewPosition), directionalLights[0].direction), 0.), 2.5);
reflectedLight.directDiffuse += directionalLights[0].color * diffuseColor.rgb * vec3(1.05, 1.1, .6) * RECIPROCAL_PI * through * open * .5;
#endif`,
        );
    };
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

  private makeGround() {
    const material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.94, metalness: 0 });
    material.onBeforeCompile = (s) => {
      s.uniforms.uMeadow = { value: MEADOW };
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vAt;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvAt = position;');
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>\nvarying vec3 vAt;\nuniform vec3 uMeadow;\n${NOISE}`)
        .replace(
          '#include <color_fragment>',
          `#include <color_fragment>
vec2 plan = vAt.xz;
float grain = fbm2(plan * .55) * .6 + n2(plan * 2.9) * .25 + n2(plan * .045) * .45;
vec3 paint = mix(uMeadow, vec3(.2, .25, .07), smoothstep(.45, .8, n2(plan * .021 + 9.)) * .6) * (.7 + grain * .5);
// Bare, darker ground close round the trunk, where little grows.
paint *= mix(.62, 1., smoothstep(.2, 2.6, length(plan) + (n2(plan * 1.3) - .5) * 1.2));
diffuseColor.rgb = paint;`,
        );
    };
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
    return new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 0, side: THREE.DoubleSide }));
  }

  /** Grass round the tree: thick near it, thinning to nothing where the meadow is only colour. */
  private makeGrass() {
    const blade = tuft();
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(blade.length), 3));
    geometry.setAttribute('aBlade', new THREE.Float32BufferAttribute(blade, 3));
    geometry.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(blade.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    const count = this.lite ? 26_000 : 120_000;
    const root = new Float32Array(count * 4);
    let seed = 11;
    const random = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
    for (let i = 0; i < count; i++) {
      const r = 0.3 + REACH * Math.pow(random(), 0.72), a = random() * Math.PI * 2;
      root.set([Math.cos(a) * r, Math.sin(a) * r, random(), random()], i * 4);
    }
    geometry.setAttribute('aRoot', new THREE.InstancedBufferAttribute(root, 4));
    geometry.instanceCount = count;
    const material = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.82, metalness: 0, side: THREE.DoubleSide });
    material.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.shared, { uMeadow: { value: MEADOW } });
      s.vertexShader = s.vertexShader
        .replace('#include <common>', `#include <common>
attribute vec3 aBlade;
attribute vec4 aRoot;
uniform vec3 uMeadow;
uniform float uTime;
varying vec3 vTint;
${NOISE}`)
        .replace('#include <begin_vertex>', `
vec2 at = aRoot.xy;
float away = distance(cameraPosition, vec3(at.x, 0., at.y));
float size = (.3 + .42 * aRoot.w) * (1. - smoothstep(.7, 1., length(at) / ${REACH}.)) * smoothstep(.3, 1.6, length(at) + aRoot.z);
float turn = aRoot.w * 6.2832;
vec3 shape = vec3(aBlade.x * cos(turn) - aBlade.z * sin(turn), aBlade.y, aBlade.x * sin(turn) + aBlade.z * cos(turn));
shape.xz *= 1. + away * .03;
float gust = sin(uTime * 1.3 + at.x * .21 + at.y * .17) * .6 + sin(uTime * 3.4 + at.x * 1.1 - at.y * .7) * .3 + sin(uTime * .5 - at.x * .04 + at.y * .05);
vec3 transformed = vec3(at.x, -.03, at.y) + (shape + vec3(gust, 0., gust * .45) * aBlade.y * aBlade.y * .13) * size;
vec3 paint = mix(uMeadow, vec3(.2, .25, .07), smoothstep(.45, .8, n2(at * .021 + 9.)) * .6) * (.72 + fbm2(at * .55) * .3 + n2(at * .045) * .22);
vec3 tip = mix(vec3(1.02, 1.3, .78), vec3(1.42, 1.34, .72), smoothstep(.68, 1., aRoot.z));
vTint = paint * mix(vec3(.5), tip, aBlade.y);`);
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vTint;')
        .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb = vTint;')
        .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize((viewMatrix * vec4(0., 1., 0., 0.)).xyz);');
    };
    const grass = new THREE.Mesh(geometry, material);
    grass.frustumCulled = false;
    grass.receiveShadow = true;
    return grass;
  }

  private tick = (time: number) => {
    this.frame = requestAnimationFrame(this.tick);
    const dt = Math.max(0, Math.min(0.05, (time - this.last) / 1000 || 0));
    this.last = time;
    this.orbit.update();
    if (!this.still) this.shared.uTime.value = time / 1000;
    this.dome.position.copy(this.camera.position);
    this.dome.scale.setScalar(3000);
    this.composer.render(dt);
  };

  /** Runs the scene forward without waiting for the screen: for checks, and for a page that is not in view. */
  advance(seconds: number) {
    cancelAnimationFrame(this.frame);
    for (let t = 0; t < seconds; t += 1 / 30) {
      this.tick(this.last + 1000 / 30);
      cancelAnimationFrame(this.frame);
    }
    this.last = performance.now();
    this.frame = requestAnimationFrame(this.tick);
  }

  private fit() {
    const { clientWidth: w, clientHeight: h } = this.host;
    if (!w || !h) return;
    const pixels = Math.min(devicePixelRatio, this.lite ? 1.5 : 2);
    this.renderer.setPixelRatio(pixels);
    this.renderer.setSize(w, h, false);
    this.composer.setPixelRatio(pixels);
    this.composer.setSize(w, h);
    this.camera.aspect = w / h;
    // A tall, narrow frame steps back so the crown still fits across it.
    this.camera.fov = w >= h ? 30 : Math.min(58, (2 * Math.atan(Math.tan((30 * Math.PI) / 360) * Math.min(h / w, 2.2)) * 180) / Math.PI);
    this.camera.updateProjectionMatrix();
  }

  dispose() {
    cancelAnimationFrame(this.frame);
    this.untrack();
    this.watcher.disconnect();
    this.orbit.dispose();
    this.composer.dispose();
    this.renderer.dispose();
    this.canvas.remove();
  }
}
