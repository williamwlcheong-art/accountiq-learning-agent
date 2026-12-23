"use client";

import { useEffect } from "react";

// Review data stays in memory. Browsers display their own warning on exit.
export function useReviewExitWarning(unsaved: boolean) {
  useEffect(() => {
    if (!unsaved) return;
    function warn(event: BeforeUnloadEvent) {
      event.preventDefault();
      event.returnValue = "";
    }
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [unsaved]);
}
