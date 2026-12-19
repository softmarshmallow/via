import { createMDX } from 'fumadocs-mdx/next';

const withMDX = createMDX();

/** @type {import('next').NextConfig} */
const config = {
  output: 'export',
  trailingSlash: true,
  // No image server in a static export: serve pictures as they are.
  images: { unoptimized: true },
  reactStrictMode: true,
};

export default withMDX(config);
