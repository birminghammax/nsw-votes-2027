import type { NextConfig } from "next";
import path from "node:path";

const hosted = process.env.NEXT_PRIVATE_STANDALONE === "true";
export default {
  poweredByHeader: false,
  async headers() {
    const dev = process.env.NODE_ENV === "development";
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "no-referrer" },
          {
            key: "Permissions-Policy",
            value: "camera=(), microphone=(), geolocation=(), payment=()",
          },
          { key: "Strict-Transport-Security", value: "max-age=31536000" },
          {
            key: "Content-Security-Policy",
            value: [
              "default-src 'self'",
              "base-uri 'none'",
              "frame-ancestors 'none'",
              "form-action 'self'",
              "object-src 'none'",
              "frame-src 'none'",
              "img-src 'self' data: blob:",
              "worker-src 'self' blob:",
              "style-src 'self' 'unsafe-inline'",
              "script-src 'self' 'unsafe-inline'" +
                (dev ? " 'unsafe-eval'" : ""),
              "connect-src 'self'" + (dev ? " ws: wss:" : ""),
            ].join("; "),
          },
        ],
      },
    ];
  },
  serverExternalPackages: hosted ? ["pg"] : ["pg", "@electric-sql/pglite"],
  ...(hosted
    ? {
        webpack(config) {
          config.resolve.alias["@electric-sql/pglite$"] =
            path.resolve("no-local-db.mjs");
          return config;
        },
      }
    : {}),
  devIndicators: false,
  agentRules: false,
  experimental: { agentUpgrade: false },
} satisfies NextConfig;
