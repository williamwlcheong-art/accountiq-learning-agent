import { existsSync } from "node:fs";
import { spawn } from "node:child_process";
import path from "node:path";

const e2eDistDir = process.env.ACCOUNTIQ_E2E_DIST_DIR?.trim();
const isolatedE2eBuild = process.env.ACCOUNTIQ_E2E_MODE?.trim() === "true" || Boolean(e2eDistDir);
const buildDir = isolatedE2eBuild ? e2eDistDir || ".next-e2e" : ".next";
const serverPath = path.resolve(process.cwd(), buildDir, "standalone", "server.js");

if (!existsSync(serverPath)) {
  throw new Error(`Standalone server was not found at ${serverPath}. Build the configured output first.`);
}

process.env.PORT ||= "3000";
process.env.HOSTNAME ||= "127.0.0.1";

const server = spawn(process.execPath, [serverPath], {
  stdio: "inherit",
  env: process.env,
});

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => server.kill(signal));
}

server.on("error", (error) => {
  console.error("Could not start the standalone AccountIQ server.", error);
  process.exitCode = 1;
});

server.on("exit", (code, signal) => {
  process.exitCode = code ?? (signal ? 1 : 0);
});
