import { useEffect } from 'react';

/** For a page that is a tool, not a document: a swipe must not go back a page and a pinch must not zoom it. */
export function useToolPage() {
  useEffect(() => {
    const roots = [document.documentElement, document.body];
    const before = roots.map((r) => r.style.overscrollBehavior);
    for (const r of roots) r.style.overscrollBehavior = 'none';
    const pinch = (e: WheelEvent) => { if (e.ctrlKey) e.preventDefault(); };
    const gesture = (e: Event) => e.preventDefault(); // Safari's own pinch
    addEventListener('wheel', pinch, { passive: false });
    for (const name of ['gesturestart', 'gesturechange', 'gestureend']) addEventListener(name, gesture, { passive: false });
    return () => {
      roots.forEach((r, i) => (r.style.overscrollBehavior = before[i]));
      removeEventListener('wheel', pinch);
      for (const name of ['gesturestart', 'gesturechange', 'gestureend']) removeEventListener(name, gesture);
    };
  }, []);
}
