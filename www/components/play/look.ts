import * as THREE from 'three';
import type { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// What the Play pages share: the light and the air of the film on the home page (examples/showreel/
// short/landscape.py, in linear colour), the film's last grade, and how a trackpad moves the view.

export const SUN = new THREE.Vector3(-0.92, 0.54, -0.3).normalize(); // towards the sun
export const SUN_COLOUR = new THREE.Color().setRGB(1, 0.71, 0.39);
export const SKY_LIGHT = new THREE.Color().setRGB(0.42, 0.72, 1.0);
export const MIST = new THREE.Color().setRGB(0.38, 0.57, 0.83);
export const HORIZON = new THREE.Color().setRGB(2.7 * 0.47, 2.45 * 0.47, 2.04 * 0.47);
export const ZENITH = new THREE.Color().setRGB(0.25 * 0.47, 0.65 * 0.47, 1.18 * 0.47);

export const NOISE = /* glsl */ `
float h2(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
float fbm2(vec2 p) { return n2(p) * .5 + n2(p * 2.03 + 11.) * .3 + n2(p * 4.1 + 23.) * .2; }
`;

/** The sky: the film's gradient from the horizon up, with the sun in it. */
export function sky() {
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
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), material);
  dome.frustumCulled = false;
  dome.renderOrder = -10;
  return dome;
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

// The last step: a little more contrast and colour, and darker corners, as a graded film has.
export const GRADE = {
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
