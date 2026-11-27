import type { NextConfig } from "next";

// The browser calls /api/* on this app's own origin; Next.js forwards it to the Scout API, so the httpOnly session
// cookie is first-party. Read when the server starts (dev) or at build time (next build / next start).
const API_ORIGIN = `http://127.0.0.1:${process.env.SCOUT_API_PORT ?? "8077"}`;

const nextConfig: NextConfig = {
  distDir: process.env.SCOUT_NEXT_DIST ?? ".next", // the e2e build goes to .e2e/next (tests/start-web.mjs)
  devIndicators: false, // the floating "N" badge covers the sidebar on a projector
  cacheComponents: true,
  partialPrefetching: true,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` }];
  },
  experimental: {
    // the default 30 s would cut off a Gmail sign-in (up to 180 s) and local-Llama screening or compare calls
    proxyTimeout: 300_000,
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
