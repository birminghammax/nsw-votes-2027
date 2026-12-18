import { defineCloudflareConfig } from "@opennextjs/cloudflare";

// Avoid Turbopack's package junctions during OpenNext standalone tracing on Windows.
export default {
  ...defineCloudflareConfig(),
  buildCommand: "npm run build -- --webpack",
};
