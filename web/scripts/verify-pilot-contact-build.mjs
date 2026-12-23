import nextEnv from "@next/env";
import { readdir, readFile } from "node:fs/promises";
import path from "node:path";

const projectRoot = process.cwd();
const { loadEnvConfig } = nextEnv;
loadEnvConfig(projectRoot);
const e2eDistDir = process.env.ACCOUNTIQ_E2E_DIST_DIR?.trim();
const configuredBuildDir = process.env.ACCOUNTIQ_E2E_MODE?.trim() === "true" || Boolean(e2eDistDir)
  ? e2eDistDir || ".next-e2e"
  : ".next";
const buildRoot = path.resolve(projectRoot, configuredBuildDir);
if (buildRoot === projectRoot || !buildRoot.startsWith(`${projectRoot}${path.sep}`)) {
  console.error("Pilot-contact build audit requires a build directory inside the web project.");
  process.exit(1);
}

const emailPattern = /^[A-Z0-9_%+-]+(?:\.[A-Z0-9_%+-]+)*@(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,63}$/i;
const publicContactApproved =
  process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED?.trim().toLowerCase() === "true";
const publicContact = process.env.ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL?.trim() ?? "";

if (publicContactApproved && !emailPattern.test(publicContact)) {
  console.error("A valid ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL is required when public contact is approved.");
  process.exit(1);
}

const allowedPublicContact = publicContactApproved ? publicContact.toLowerCase() : "";
const configuredContacts = [
  process.env.NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL?.trim() ?? "",
  process.env.ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL?.trim() ?? "",
  publicContact,
];
const contactsToKeepPrivate = [...new Set(
  configuredContacts
    .filter(Boolean)
    .map((address) => address.toLowerCase())
    .filter((address) => address !== allowedPublicContact),
)];

async function listFiles(directory) {
  let entries;
  try {
    entries = await readdir(directory, { withFileTypes: true });
  } catch (error) {
    if (error?.code === "ENOENT") return [];
    throw error;
  }

  const nested = await Promise.all(entries.map(async (entry) => {
    const entryPath = path.join(directory, entry.name);
    if (entry.isDirectory()) return listFiles(entryPath);
    if (entry.isFile()) return [entryPath];
    return [];
  }));
  return nested.flat();
}

const artifactDirectories = ["server", "static", "standalone"].map((directory) =>
  path.join(buildRoot, directory),
);
const artifactFiles = [...new Set((await Promise.all(
  artifactDirectories.map((directory) => listFiles(directory)),
)).flat())];

if (artifactFiles.length === 0) {
  console.error("Next.js build artifacts were not found for the pilot-contact audit.");
  process.exit(1);
}

const leakedContacts = new Set();
for (const artifact of artifactFiles) {
  const content = (await readFile(artifact)).toString("utf8").toLowerCase();
  for (const contact of contactsToKeepPrivate) {
    if (content.includes(contact)) leakedContacts.add(contact);
  }
  if (allowedPublicContact && artifact.startsWith(path.join(buildRoot, "static"))) {
    if (content.includes(allowedPublicContact)) leakedContacts.add(allowedPublicContact);
  }
}

if (leakedContacts.size > 0) {
  console.error("Pilot-contact build audit failed: an unapproved contact address is present in build artifacts.");
  process.exit(1);
}

console.log(`Pilot-contact build audit passed for ${path.relative(projectRoot, buildRoot)}; no unapproved contact address was embedded.`);
