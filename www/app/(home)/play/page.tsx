import type { Metadata } from 'next';
import { Play } from '@/components/play/play';

export const metadata: Metadata = {
  title: 'Play',
  description: "Shape an island in your browser. Each stroke writes a line of text, and via's compiler rebuilds the world from it.",
};

export default function PlayPage() {
  return <Play />;
}
