import { AuthCard } from "@/components/auth/auth-card";
import { getCurrentUser } from "@/lib/auth";
import { redirect } from "next/navigation";
import { serverApiFetch } from "@/lib/server-api";
import { getPilotConfig } from "@/lib/pilot-config";

export default async function LoginPage({ searchParams }: {
  searchParams: Promise<{ mode?: string | string[] }>;
}) {
  const user = await getCurrentUser();
  if (user) redirect(user.is_admin ? "/admin" : "/wizard");
  const [pilot, authConfig] = await Promise.all([
    getPilotConfig(),
    serverApiFetch<{ password_reset_available: boolean }>("/auth/config")
      .catch(() => ({ password_reset_available: false })),
  ]);
  const { mode } = await searchParams;
  const startRegistration = mode === "register" && pilot?.registration_available === true && !pilot.operator_only;

  return (
    <main className="auth-page">
      <AuthCard
        operatorOnly={pilot?.operator_only ?? true}
        registrationAvailable={pilot?.registration_available ?? false}
        passwordResetAvailable={authConfig.password_reset_available}
        startRegistration={startRegistration}
      />
    </main>
  );
}
