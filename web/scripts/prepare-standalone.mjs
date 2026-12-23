import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import path from "node:path";

const e2eDistDir = process.env.ACCOUNTIQ_E2E_DIST_DIR?.trim();
const configuredBuildDir = process.env.ACCOUNTIQ_E2E_MODE?.trim() === "true" || Boolean(e2eDistDir)
  ? e2eDistDir || ".next-e2e"
  : ".next";
const projectRoot = path.resolve(process.cwd());
const buildDir = path.resolve(projectRoot, configuredBuildDir);
if (buildDir === projectRoot || !buildDir.startsWith(`${projectRoot}${path.sep}`)) {
  throw new Error("Standalone preparation requires a build directory inside the web project.");
}

const relativeBuildDir = path.relative(projectRoot, buildDir);
const standaloneDir = path.join(relativeBuildDir, "standalone");
const standaloneNextDir = path.join(standaloneDir, relativeBuildDir);
if (relativeBuildDir !== ".next") {
  rmSync(path.join(standaloneDir, ".next"), { force: true, recursive: true });
}

mkdirSync(standaloneNextDir, { recursive: true });
rmSync(`${standaloneNextDir}/static`, { force: true, recursive: true });
rmSync(`${standaloneDir}/public`, { force: true, recursive: true });

cpSync(path.join(relativeBuildDir, "static"), path.join(standaloneNextDir, "static"), { recursive: true });

// Include the fictional fixture only in isolated standalone test builds.
const fixtureName = "synthetic-nz-financial-statements-scan.pdf";
const fixtureDir = path.join(standaloneDir, "test-fixtures");
rmSync(path.join(fixtureDir, fixtureName), { force: true });
if (process.env.ACCOUNTIQ_E2E_MODE === "true") {
  const fixtureSource = path.resolve(projectRoot, "../tests/fixtures", fixtureName);
  if (existsSync(fixtureSource)) {
    mkdirSync(fixtureDir, { recursive: true });
    cpSync(fixtureSource, path.join(fixtureDir, fixtureName));
  }
}

if (existsSync("public")) {
  cpSync("public", path.join(standaloneDir, "public"), { recursive: true });
}
