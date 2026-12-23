import type { NextConfig } from "next";

const e2eDistDir = process.env.ACCOUNTIQ_E2E_DIST_DIR?.trim();
// Some E2E cases turn E2E behavior off to exercise production-like routes.
// Keep their build output isolated from a developer's normal `.next` server.
const useIsolatedE2eOutput = process.env.ACCOUNTIQ_E2E_MODE === "true" || Boolean(e2eDistDir);

const nextConfig: NextConfig = {
  ...(useIsolatedE2eOutput ? { distDir: e2eDistDir || ".next-e2e" } : {}),
  output: "standalone",
  turbopack: {
    root: process.cwd(),
  },
};

export default nextConfig;
