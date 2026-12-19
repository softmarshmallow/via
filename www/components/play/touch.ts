import * as THREE from 'three/webgpu';
import type { OrbitControls } from 'three/addons/controls/OrbitControls.js';

/** How far a touch camera looks down: a top quarter view, 46 degrees from straight down. */
export const QUARTER = 0.8;
/** The flattest view two fingers keep: lower than this, a finger near the horizon reaches too far. */
const FLATTEST = 1.05;
/** How far inside the land's edge the point looked at stays, in metres. */
const EDGE = 60;

export type Ground = {
  /** The height of the land at a point. */
  height(x: number, z: number): number;
  /** The land's edges, so the camera cannot leave it. */
  box(): { x0: number; x1: number; z0: number; z1: number } | null;
};

/**
 * Two fingers on a touch screen move the camera like a map seen from above. Moving them together
 * slides the ground with them; pinching zooms toward the middle of the screen; twisting turns the
 * view about the middle of the screen. The camera's tilt stays as it is (and no flatter than a
 * map-like view), and what it looks at stays on the land. One finger is left to the page.
 */
export function twoFingers(canvas: HTMLElement, camera: THREE.PerspectiveCamera, orbit: OrbitControls, ground: Ground) {
  const touches = new Map<number, { x: number; y: number }>();
  let last: { mid: THREE.Vector2; gap: number; turn: number } | null = null;
  const ray = new THREE.Raycaster();
  const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
  const around = new THREE.Spherical();

  // Where a point of the screen meets the level the camera looks at, or null above the horizon.
  const under = (x: number, y: number) => {
    const box = canvas.getBoundingClientRect();
    camera.updateMatrixWorld();
    ray.setFromCamera(new THREE.Vector2(((x - box.left) / box.width) * 2 - 1, 1 - ((y - box.top) / box.height) * 2), camera);
    plane.constant = -orbit.target.y;
    return ray.ray.intersectPlane(plane, new THREE.Vector3());
  };
  const shape = () => {
    const [a, b] = [...touches.values()];
    return {
      mid: new THREE.Vector2((a.x + b.x) / 2, (a.y + b.y) / 2),
      gap: Math.max(1, Math.hypot(b.x - a.x, b.y - a.y)),
      turn: Math.atan2(b.y - a.y, b.x - a.x),
    };
  };
  // Puts the eye where the aim, the distance, the turn and the tilt say.
  const place = () => {
    const box = ground.box();
    const aim = orbit.target;
    if (box) { // a little inside the edge, so some land is always in view
      aim.x = THREE.MathUtils.clamp(aim.x, box.x0 + EDGE, box.x1 - EDGE);
      aim.z = THREE.MathUtils.clamp(aim.z, box.z0 + EDGE, box.z1 - EDGE);
    }
    aim.y += (ground.height(aim.x, aim.z) - aim.y) * 0.25; // follows the land, smoothly
    around.radius = THREE.MathUtils.clamp(around.radius, orbit.minDistance, orbit.maxDistance);
    around.phi = Math.min(around.phi, FLATTEST);
    camera.position.copy(aim).add(new THREE.Vector3().setFromSpherical(around));
    camera.lookAt(aim);
  };
  const begin = () => {
    last = shape();
    around.setFromVector3(camera.position.clone().sub(orbit.target));
    orbit.enabled = false; // the camera's own controls would fight over the same fingers
  };

  const down = (e: PointerEvent) => {
    if (e.pointerType !== 'touch') return;
    touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (touches.size === 2) begin();
    else if (touches.size > 2) last = null; // a third finger: hold still until it lifts
  };
  const move = (e: PointerEvent) => {
    if (!touches.has(e.pointerId)) return;
    touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (touches.size !== 2 || !last) return;
    const now = shape();

    // Slide: the ground that was under the fingers comes with them. A step that would reach past
    // the horizon, or jump far, is skipped rather than followed.
    const from = under(last.mid.x, last.mid.y), to = under(now.mid.x, now.mid.y);
    if (from && to) {
      const slide = from.sub(to);
      slide.y = 0;
      if (slide.length() < around.radius * 0.5) orbit.target.add(slide);
    }
    // Twist: turn about the middle of the screen, the way the fingers turned.
    const spin = now.turn - last.turn;
    around.theta += Math.atan2(Math.sin(spin), Math.cos(spin));
    // Pinch: closer as the fingers spread.
    around.radius *= last.gap / now.gap;
    place();
    last = now;
  };
  const up = (e: PointerEvent) => {
    if (!touches.delete(e.pointerId)) return;
    if (touches.size === 2) begin();
    else last = null;
    if (touches.size === 0) orbit.enabled = true;
  };

  // Capture, so this sees the fingers before the camera's own controls do.
  canvas.addEventListener('pointerdown', down, { capture: true });
  canvas.addEventListener('pointermove', move, { capture: true });
  canvas.addEventListener('pointerup', up, { capture: true });
  canvas.addEventListener('pointercancel', up, { capture: true });
  return () => {
    canvas.removeEventListener('pointerdown', down, { capture: true });
    canvas.removeEventListener('pointermove', move, { capture: true });
    canvas.removeEventListener('pointerup', up, { capture: true });
    canvas.removeEventListener('pointercancel', up, { capture: true });
  };
}

/** A top quarter view of the point the camera looks at, from the side it already looks from. */
export function quarterView(camera: THREE.PerspectiveCamera, orbit: OrbitControls, ground: Ground, distance: number) {
  const aim = orbit.target;
  aim.y = ground.height(aim.x, aim.z);
  const around = new THREE.Spherical().setFromVector3(camera.position.clone().sub(aim));
  around.phi = QUARTER;
  around.radius = distance;
  camera.position.copy(aim).add(new THREE.Vector3().setFromSpherical(around));
  camera.lookAt(aim);
  orbit.update();
}
