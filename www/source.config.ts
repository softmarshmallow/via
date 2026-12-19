import { defineConfig } from 'fumadocs-mdx/config';

// The repo's Markdown uses a few code languages the highlighter doesn't know (e.g. ebnf): show them as plain text.
export default defineConfig({
  mdxOptions: {
    rehypeCodeOptions: { fallbackLanguage: 'text' },
  },
});
