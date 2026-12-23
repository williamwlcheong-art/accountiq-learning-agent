import { serverApiFetch } from "@/lib/server-api";

export type PilotConfig = {
  operator_only: boolean;
  payments_enabled: boolean;
  checkout_available: boolean;
  test_checkout: boolean;
  registration_available: boolean;
};

// Access controls depend on a complete response. Treat outages and malformed
// responses alike so callers cannot accidentally open a closed workflow.
export async function getPilotConfig(): Promise<PilotConfig | null> {
  try {
    const value = await serverApiFetch<unknown>("/pilot/config");
    if (!value || typeof value !== "object") return null;
    const config = value as Record<string, unknown>;
    const keys = ["operator_only", "payments_enabled", "checkout_available", "test_checkout", "registration_available"] as const;
    if (keys.some((key) => typeof config[key] !== "boolean")) return null;
    return Object.fromEntries(keys.map((key) => [key, config[key]])) as PilotConfig;
  } catch {
    return null;
  }
}
