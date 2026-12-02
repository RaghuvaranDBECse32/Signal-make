import type { Metadata, Viewport } from 'next';
import { DM_Sans, Manrope } from 'next/font/google';
import type { ReactNode } from 'react';
import { Header } from '@/components/Header';
import { Providers } from '@/components/Providers';
import './globals.css';

const display = Manrope({ subsets: ['latin'], variable: '--font-display', weight: ['700', '800'], display: 'swap' });
const body = DM_Sans({ subsets: ['latin'], variable: '--font-body', display: 'swap' });

export const metadata: Metadata = {
  title: { default: 'Signal — Feedback Intelligence', template: '%s · Signal' },
  description: 'Collect app store reviews and survey feedback, then see what customers want you to fix.',
  icons: { icon: [{ url: '/favicon.ico' }, { url: '/logo.svg', type: 'image/svg+xml' }], apple: '/icon-192.png' },
};
export const viewport: Viewport = {
  themeColor: [{ media: '(prefers-color-scheme: light)', color: '#f6f7fb' }, { media: '(prefers-color-scheme: dark)', color: '#0d0f12' }],
};

// Runs before first paint so a saved theme never flashes the wrong colours.
const THEME_SCRIPT = `try{var t=localStorage.getItem('signal.theme');if(t==='dark'||t==='light')document.documentElement.dataset.theme=t}catch(e){}`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable}`} suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} /></head>
      <body>
        <a className="skip-link" href="#main">Skip to main content</a>
        <Providers>
          <Header />
          <div className="shell">
            <main id="main" tabIndex={-1}>{children}</main>
          </div>
        </Providers>
        <footer className="site-footer">
          <div className="shell muted small">
            Signal 2.0 · Sentiment uses VADER (best for English). Store data comes from third parties and may be incomplete. AI text, when enabled, is labelled and is not verified fact.
          </div>
        </footer>
      </body>
    </html>
  );
}
