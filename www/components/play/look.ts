import * as THREE from 'three/webgpu';
import { Fn, dot, float, floor, fract, max, mix, normalize, pass, positionLocal, pow, renderOutput, screenUV, smoothstep, vec2, vec3, vec4 } from 'three/tsl';
import { ao } from 'three/addons/tsl/display/GTAONode.js';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import type { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// What the Play pages share: the light and the air of the film on the home page (examples/showreel/
// short/landscape.py, in linear colour), the film's last grade, and how a trackpad moves the view.
// Drawing is three.js on WebGPU, written as shader nodes; where a browser has no WebGPU, three.js
// runs the same nodes on WebGL 2.

export const SUN = new THREE.Vector3(-0.92, 0.54, -0.3).normalize(); // towards the sun
export const SUN_COLOUR = new THREE.Color().setRGB(1, 0.71, 0.39);
export const SUN_POWER = 8.7;
export const SKY_LIGHT = new THREE.Color().setRGB(0.42, 0.72, 1.0);
export const MIST = new THREE.Color().setRGB(0.38, 0.57, 0.83);
export const HORIZON = new THREE.Color().setRGB(2.7 * 0.47, 2.45 * 0.47, 2.04 * 0.47);
export const ZENITH = new THREE.Color().setRGB(0.25 * 0.47, 0.65 * 0.47, 1.18 * 0.47);

// A shader value. three's node types are deep enough that naming them here would say less than this does.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type V = any;
export const rgb = (c: THREE.Color) => vec3(c.r, c.g, c.b);
export const xyz = (v: THREE.Vector3) => vec3(v.x, v.y, v.z);

/** One that falls to nothing as `x` goes from `low` to `high`. */
export const fall = (low: V, high: V, x: V): V => float(1).sub(smoothstep(low, high, x));

/**
 * A model's own material as one whose shader can be added to, with everything the model's file
 * gave it kept. It is the copy three.js makes for itself when it draws such a material.
 */
export function open(from: THREE.Material) {
  const to = new THREE.MeshStandardNodeMaterial() as unknown as Record<string, unknown>;
  for (const key in from) if (key !== 'uuid') to[key] = (from as unknown as Record<string, unknown>)[key];
  return to as unknown as THREE.MeshStandardNodeMaterial;
}

/** A number from 0 to 1 for a place, the same every time. */
export const h2 = Fn(([at]: [V]) => {
  const p = vec2(fract(at.mul(vec2(123.34, 456.21)))).toVar();
  p.addAssign(dot(p, p.add(45.32)));
  return fract(p.x.mul(p.y));
});
/** Smooth noise over the plane. */
export const n2 = Fn(([p]: [V]) => {
  const i = floor(p);
  const f = vec2(fract(p)).toVar();
  f.assign(f.mul(f).mul(f.mul(-2).add(3)));
  return mix(mix(h2(i), h2(i.add(vec2(1, 0))), f.x), mix(h2(i.add(vec2(0, 1))), h2(i.add(vec2(1, 1))), f.x), f.y);
});
/** Three sizes of that noise laid over each other. */
export const fbm2 = Fn(([p]: [V]) => n2(p).mul(0.5).add(n2(p.mul(2.03).add(11)).mul(0.3)).add(n2(p.mul(4.1).add(23)).mul(0.2)));

/** The film's sky in a direction: its gradient from the horizon up, with the sun in it. */
export const skyColour = Fn(([dir]: [V]) => {
  const air = mix(rgb(HORIZON), rgb(ZENITH), dir.y.div(0.43).clamp(0, 1));
  const near = max(dot(dir, xyz(SUN)), 0);
  return air.add(rgb(SUN_COLOUR).mul(pow(near, 7).mul(0.28).add(pow(near, 90).mul(1.3)).add(smoothstep(0.9994, 0.9997, near).mul(18))));
});

/** The sky as a dome that goes where the eye goes. */
export function sky() {
  const material = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false });
  material.colorNode = skyColour(normalize(positionLocal));
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), material);
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return dome;
}

// The last step: a little more contrast and colour, and darker corners, as a graded film has.
const grade = Fn(([shown]: [V]) => {
  const c = shown.rgb.toVar();
  c.assign(mix(c, c.mul(c).mul(c.mul(-2).add(3)), 0.62));
  c.assign(mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, 1.2));
  const q = screenUV.sub(0.5);
  return vec4(c.mul(float(1).sub(dot(q, q).mul(0.42))), 1);
});

/**
 * How a frame is finished, as the film's is: the scene drawn once with smoothed edges, then shade
 * where surfaces meet, a little glow off the brightest parts, the film's tone curve and its grade.
 * Only the scene is drawn with smoothed edges; the steps after it work on plain pictures, and the
 * shade and the glow at half size. That is where most of a frame's time went before.
 */
export function film(renderer: THREE.WebGPURenderer, scene: THREE.Scene, camera: THREE.Camera, want: { samples: number; shade: boolean; glow: boolean }) {
  const pipeline = new THREE.RenderPipeline(renderer);
  const drawn = pass(scene, camera, { samples: want.samples });
  let colour: V = drawn.getTextureNode('output');
  if (want.shade) {
    const shade = ao(drawn.getTextureNode('depth'), null as never, camera) // no normals given: it reads them off the depth;
    shade.resolutionScale = 0.5;
    shade.radius.value = 2.2;
    shade.distanceExponent.value = 1.4;
    shade.thickness.value = 1.5;
    shade.scale.value = 1.25;
    shade.samples.value = 12;
    colour = colour.mul(mix(1, shade.getTextureNode().r, 0.9));
  }
  if (want.glow) colour = colour.add(bloom(colour, 0.09, 0.55, 1.6));
  pipeline.outputColorTransform = false;
  pipeline.outputNode = grade(renderOutput(colour));
  return pipeline;
}

/**
 * A trackpad: two fingers turn the view, with shift they slide it, and a pinch zooms. A mouse wheel
 * zooms. Nothing reaches the browser, so a sideways swipe never leaves the page. Returns how to undo it.
 */
export function trackpad(canvas: HTMLElement, camera: THREE.Camera, orbit: OrbitControls, onUse?: () => void) {
  const wheel = (e: WheelEvent) => {
    e.preventDefault();
    onUse?.();
    const legacy = (e as WheelEvent & { wheelDeltaY?: number }).wheelDeltaY ?? 0;
    const mouse = e.deltaMode !== 0 || (e.deltaX === 0 && legacy !== 0 && legacy % 120 === 0);
    if (e.ctrlKey || e.metaKey || mouse) return; // a pinch or a wheel: the camera's own zoom takes it
    e.stopImmediatePropagation();
    const offset = camera.position.clone().sub(orbit.target);
    if (e.shiftKey && orbit.enablePan) {
      const reach = offset.length() * 0.0016;
      const ahead = new THREE.Vector3(-offset.x, 0, -offset.z).normalize();
      const right = new THREE.Vector3(-ahead.z, 0, ahead.x);
      const slide = right.multiplyScalar(e.deltaX * reach).addScaledVector(ahead, -e.deltaY * reach);
      orbit.target.add(slide);
      camera.position.add(slide);
    } else {
      const around = new THREE.Spherical().setFromVector3(offset);
      around.theta -= e.deltaX * 0.0035;
      around.phi = Math.min(orbit.maxPolarAngle, Math.max(0.12, around.phi - e.deltaY * 0.0035));
      camera.position.copy(orbit.target).add(offset.setFromSpherical(around));
    }
    orbit.update();
  };
  canvas.addEventListener('wheel', wheel, { capture: true, passive: false });
  return () => canvas.removeEventListener('wheel', wheel, { capture: true });
}

/** A tuft of grass: three blades leaning out from one root, one unit tall, as triangles. */
export function tuft() {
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
  return blade;
}
