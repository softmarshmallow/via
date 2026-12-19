import type { BaseLayoutProps } from 'fumadocs-ui/layouts/shared';
import { appName, githubUrl } from './shared';

export function baseOptions(): BaseLayoutProps {
  return {
    nav: {
      title: (
        <>
          <img src="/brand/via-mark.svg" alt="" className="hidden size-6 dark:block" />
          <img src="/brand/via-mark-light.svg" alt="" className="size-6 dark:hidden" />
          <span className="font-semibold">{appName}</span>
        </>
      ),
    },
    links: [{ text: 'Play', url: '/play/' }],
    githubUrl,
  };
}
