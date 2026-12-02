'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { ThemeToggle } from './ThemeToggle';

export const NAV = [
  { href: '/', label: 'Overview' },
  { href: '/reviews', label: 'Reviews' },
  { href: '/insights', label: 'Insights' },
  { href: '/reports', label: 'Reports' },
  { href: '/advanced', label: 'Advanced Analytics' },
];

export function Header() {
  const pathname = usePathname();
  return (
    <header className="site-header">
      <div className="shell">
        <Link href="/" className="brand">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/logo.svg" alt="" width={32} height={32} />
          Signal
        </Link>
        <nav className="nav" aria-label="Primary">
          {NAV.map((item) => (
            <Link key={item.href} href={item.href} aria-current={pathname === item.href ? 'page' : undefined}>
              {item.label}
            </Link>
          ))}
        </nav>
        <ThemeToggle />
      </div>
    </header>
  );
}
