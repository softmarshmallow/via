import type { Metadata } from 'next';
import { Tree } from '@/components/play/tree';

export const metadata: Metadata = {
  title: 'Tree generator',
  description: "via's tree generator, running in your browser. Change the seed, the height or the look and it generates the tree again.",
};

export default function TreePage() {
  return <Tree />;
}
