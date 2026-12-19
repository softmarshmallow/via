import * as THREE from 'three/webgpu';
import type { OrbitControls } from 'three/addons/controls/OrbitControls.js';

/**
 * Two fingers on a touch screen move the camera over the ground, as a map does: the ground stays
 * under the fingers. Moving them together pans, pinching zooms, twisting turns the view. One
 * finger is left to the page (it paints). The camera's tilt does not change.
 *
 * `ground(x, z)` is the height of the land at a point, or null outside it.
 */
export function twoFingers(canvas: HTMLElement, camera: THREE.PerspectiveCamera, orbit: OrbitControls, ground: (x: number, z: number) => number | null) {
  const touches = new Map<number, { x: number; y: number }>();
  let last: { mid: THREE.Vector2; gap: number; turn: number } | null = null;
  let level = 0; // the height of the plane the fingers hold
  const ray = new THREE.Raycaster();
  const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);

  // Where a point of the screen meets the held plane, or null if it looks above the horizon.
  const under = (x: number, y: number) => {
    const box = canvas.getBoundingClientRect();
    camera.updateMatrixWorld();
    ray.setFromCamera(new THREE.Vector2(((x - box.left) / box.width) * 2 - 1, 1 - ((y - box.top) / box.height) * 2), camera);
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
  const begin = () => {
    last = shape();
    // Hold the plane at the height of the land under the fingers, so that land stays under them.
    plane.constant = -orbit.target.y;
    const hit = under(last.mid.x, last.mid.y);
    const h = hit && ground(hit.x, hit.z);
    level = h ?? orbit.target.y;
    plane.constant = -level;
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
    const held = under(last.mid.x, last.mid.y);
    if (!held) { last = now; return; }
    const eye = camera.position, aim = orbit.target;

    // Twist: turn the camera about the held point, the way the fingers turned.
    const spin = now.turn - last.turn;
    const angle = Math.atan2(Math.sin(spin), Math.cos(spin));
    const axis = new THREE.Vector3(0, 1, 0);
    for (const p of [eye, aim]) p.sub(held).applyAxisAngle(axis, angle).add(held);

    // Pinch: move toward or away from the held point, inside the camera's limits.
    const reach = eye.distanceTo(held);
    const scale = THREE.MathUtils.clamp(last.gap / now.gap, orbit.minDistance / reach, orbit.maxDistance / reach);
    for (const p of [eye, aim]) p.sub(held).multiplyScalar(scale).add(held);
    camera.lookAt(aim);

    // Pan: slide over the plane so the held point is under the fingers again.
    const there = under(now.mid.x, now.mid.y);
    if (there) {
      const slide = held.sub(there);
      slide.y = 0;
      eye.add(slide);
      aim.add(slide);
    }
    last = now;
  };
  const up = (e: PointerEvent) => {
    if (!touches.delete(e.pointerId)) return;
    if (touches.size === 2) begin();
    else last = null;
    if (touches.size === 0) { orbit.enabled = true; reaim(); }
  };
  // The aim moves with the eye, so it stays in the middle of the view. If it has ended up inside the
  // land, bring it out to the land's surface along the line of sight, so the next turn is about
  // something in view. The eye does not move, so the picture does not change.
  const reaim = () => {
    const eye = camera.position, ahead = orbit.target.clone().sub(eye);
    const reach = ahead.length();
    ahead.normalize();
    for (let t = 0, step = 1.5; t < reach; t += step, step *= 1.012) {
      const p = eye.clone().addScaledVector(ahead, t);
      const h = ground(p.x, p.z);
      if (h !== null && p.y <= h) {
        if (t > orbit.minDistance) orbit.target.copy(p);
        return;
      }
    }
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
