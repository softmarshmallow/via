import type { Metadata } from 'next';
import { Inter, Inter_Tight, JetBrains_Mono } from 'next/font/google';
import { Provider } from '@/components/provider';
import './global.css';

// Docs use Fumadocs' own type (Inter); the home page uses Inter Tight and JetBrains Mono.
const inter = Inter({ subsets: ['latin'] });
const interTight = Inter_Tight({ subsets: ['latin'], variable: '--font-inter-tight' });
const mono = JetBrains_Mono({ subsets: ['latin'], variable: '--font-jetbrains-mono' });

export const metadata: Metadata = {
  metadataBase: new URL('https://viaengine.org'),
  title: { default: 'via', template: '%s | via' },
  description: 'A world compiler for games. Free and open source.',
  icons: { icon: '/favicon.svg', apple: '/apple-touch-icon.png' },
  // The picture a shared link shows: text only, drawn from design/og/og.html. Docs pages set their own.
  openGraph: {
    type: 'website',
    siteName: 'via',
    images: [{ url: '/og.png', width: 1200, height: 630, alt: 'via: a world compiler for games. Free and open source.' }],
  },
  twitter: { card: 'summary_large_image' },
};

export default function Layout({ children }: LayoutProps<'/'>) {
  return (
    <html lang="en" className={`${inter.className} ${interTight.variable} ${mono.variable}`} suppressHydrationWarning>
      <body className="flex flex-col min-h-screen">
        <Provider>{children}</Provider>
      </body>
    </html>
  );
}
