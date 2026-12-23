import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, rmSync, writeFileSync } from "node:fs";
import { randomUUID } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";
import test from "node:test";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const auditScript = path.join(projectRoot, "scripts", "verify-pilot-contact-build.mjs");

for (const contactVariable of ["NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL", "ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL"]) test(`contact audit rejects ${contactVariable} in build artifacts`, () => {
  const outputDirectory = `.next-contact-audit-${randomUUID()}`;
  const outputRoot = path.join(projectRoot, outputDirectory);
  const privateContact = "audit-private@example.invalid";

  try {
    const staticDirectory = path.join(outputRoot, "static");
    mkdirSync(staticDirectory, { recursive: true });
    writeFileSync(path.join(staticDirectory, "contact.js"), `const email = "${privateContact}";`);

    const result = spawnSync(process.execPath, [auditScript], {
      cwd: projectRoot,
      encoding: "utf8",
      env: {
        ...process.env,
        ACCOUNTIQ_E2E_MODE: "false",
        ACCOUNTIQ_E2E_DIST_DIR: outputDirectory,
        ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED: "false",
        ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL: "",
        NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL: "",
        ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL: "",
        [contactVariable]: privateContact,
      },
    });

    assert.equal(result.error, undefined, result.error?.message);
    assert.equal(result.status, 1, `${result.stdout}\n${result.stderr}`);
    assert.match(result.stderr, /an unapproved contact address is present/i);
  } finally {
    rmSync(outputRoot, { recursive: true, force: true });
  }
});
