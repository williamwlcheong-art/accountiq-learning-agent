"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

export function LogoutButton({ beforeLogout }: { beforeLogout?: () => boolean | Promise<boolean> }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);

  async function logout() {
    if (!window.dispatchEvent(new Event("accountiq:before-sign-out", { cancelable: true }))) return;
    setBusy(true);
    try {
      if (beforeLogout && !await beforeLogout()) return;
      await fetch("/api/backend/auth/logout", {
        method: "POST",
        credentials: "include",
      });
      router.replace("/login");
      router.refresh();
    } finally {
      setBusy(false);
    }
  }

  return (
    <button className="button button-secondary" onClick={logout} disabled={busy}>
      {busy ? "Signing out…" : "Sign out"}
    </button>
  );
}
