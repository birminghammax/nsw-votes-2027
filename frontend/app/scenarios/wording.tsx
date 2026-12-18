"use client";
import { useEffect, useState } from "react";
import type { Source } from "./contract";

// Only the protected loopback server installs this adapter.
declare global {
  interface Window {
    nswPrivateReview: {
      (kind: "study", signal: AbortSignal): Promise<Response>;
      (kind: "wording"): Promise<string>;
    };
  }
}

export default function Wording({ mode }: { mode: Source["mode"] }) {
  const [label, set] = useState("");
  useEffect(() => {
    if (mode === "private" && window.nswPrivateReview)
      window
        .nswPrivateReview("wording")
        .then(set)
        .catch(() => set(""));
  }, [mode]);
  return label || null;
}
