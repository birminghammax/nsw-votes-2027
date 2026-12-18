import type { NextConfig } from "next";
export default {
  serverExternalPackages: ["pg", "@electric-sql/pglite"],
  devIndicators: false,
  agentRules: false,
  experimental: { agentUpgrade: false },
} satisfies NextConfig;
