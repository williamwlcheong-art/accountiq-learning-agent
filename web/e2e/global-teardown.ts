import { rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";

export default async function globalTeardown() {
  if (process.env.ACCOUNTIQ_E2E_CLEANUP_TEMP_ROOT !== "true") return;

  const tempRoot = process.env.ACCOUNTIQ_E2E_DATA_ROOT?.trim();
  if (!tempRoot) return;

  const resolvedTempRoot = path.resolve(tempRoot);
  if (path.dirname(resolvedTempRoot) !== path.resolve(os.tmpdir())
    || !path.basename(resolvedTempRoot).startsWith("accountiq-e2e-")) {
    throw new Error("Refusing to clean an E2E directory outside its generated temporary root.");
  }

  await rm(resolvedTempRoot, { recursive: true, force: true });
}
