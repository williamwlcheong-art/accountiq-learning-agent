import { redirect } from "next/navigation";

import { serverApiFetch, ServerApiError } from "@/lib/server-api";
import type { CurrentUser } from "@/types/domain";

export async function getCurrentUser(): Promise<CurrentUser | null> {
  try {
    return await serverApiFetch<CurrentUser>("/auth/me");
  } catch {
    return null;
  }
}

export async function requireUser(): Promise<CurrentUser> {
  try {
    return await serverApiFetch<CurrentUser>("/auth/me");
  } catch (error) {
    if (error instanceof ServerApiError && (error.status === 401 || error.status === 403)) {
      redirect("/login");
    }
    throw error;
  }
}

export async function requireAdmin(): Promise<CurrentUser> {
  const user = await requireUser();
  if (!user.is_admin) redirect("/wizard");
  return user;
}
