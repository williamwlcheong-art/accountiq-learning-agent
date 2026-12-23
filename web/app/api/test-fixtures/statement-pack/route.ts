import { readFile } from "node:fs/promises";
import path from "node:path";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

function isLocalUsabilitySandbox(request: Request) {
  const hostname = new URL(request.url).hostname.toLowerCase();

  return process.env.ACCOUNTIQ_USABILITY_SANDBOX === "true"
    && process.env.ACCOUNTIQ_E2E_MODE === "true"
    && process.env.ACCOUNTIQ_E2E_REAL_INGESTION === "true"
    && process.env.ACCOUNTIQ_DEPLOYMENT_ENV === "test"
    && process.env.ACCOUNTIQ_SELF_REGISTRATION_ENABLED === "true"
    && (hostname === "127.0.0.1" || hostname === "localhost");
}

function notFound() {
  return new Response(null, {
    status: 404,
    headers: { "Cache-Control": "no-store" },
  });
}

export async function GET(request: Request) {
  if (!isLocalUsabilitySandbox(request)) return notFound();

  try {
    const filename = "synthetic-nz-financial-statements-scan.pdf";
    // Standalone test builds package the fixture beside the server. The
    // development server reads the same source file from the test directory.
    const fixture = await readFile(path.resolve(process.cwd(), "test-fixtures", filename))
      .catch(() => readFile(path.resolve(process.cwd(), "../tests/fixtures", filename)));

    return new Response(new Uint8Array(fixture), {
      headers: {
        "Cache-Control": "no-store",
        "Content-Disposition": 'attachment; filename="AccountIQ-fictional-statement-sample.pdf"',
        "Content-Length": String(fixture.byteLength),
        "Content-Type": "application/pdf",
        "X-Content-Type-Options": "nosniff",
      },
    });
  } catch {
    return notFound();
  }
}
