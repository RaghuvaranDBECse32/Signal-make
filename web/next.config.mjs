const isDev = process.env.NODE_ENV === 'development';
const staticExport = process.env.SIGNAL_STATIC_EXPORT === '1';
const backend = (process.env.BACKEND_URL || 'http://localhost:8000').replace(/\/$/, '');

// Script CSP keeps 'unsafe-inline' for the tiny pre-paint theme script and Next's bootstrap.
// A nonce-based policy via middleware is a documented hardening step (docs/SECURITY.md).
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${isDev ? " 'unsafe-eval'" : ''}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: https://*.mzstatic.com https://*.googleusercontent.com https://*.ggpht.com",
  "font-src 'self' data:",
  "connect-src 'self'",
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "object-src 'none'",
].join('; ');

/** @type {import('next').NextConfig} */
const nextConfig = {
  ...(staticExport
    ? { output: 'export', images: { unoptimized: true } }
    : { output: 'standalone' }),
  reactStrictMode: true,
  poweredByHeader: false,
  // Static Render mode sends /backend directly to FastAPI through Nginx.
  // Local development keeps the Next.js same-origin rewrite for convenience.
  ...(staticExport
    ? {}
    : {
        async rewrites() {
          return [{ source: '/backend/:path*', destination: `${backend}/:path*` }];
        },
        async headers() {
          return [
            {
              source: '/:path*',
              headers: [
                { key: 'Content-Security-Policy', value: csp },
                { key: 'X-Content-Type-Options', value: 'nosniff' },
                { key: 'X-Frame-Options', value: 'DENY' },
                { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
                { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
                { key: 'Strict-Transport-Security', value: 'max-age=63072000; includeSubDomains' },
              ],
            },
          ];
        },
      }),
};

export default nextConfig;
