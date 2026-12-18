"use client";
import { useEffect, useState } from "react";
import type { Source } from "./contract";

export default function Wording({ mode }: { mode: Source["mode"] }) {
  const [label, set] = useState("");
  useEffect(() => {
    if (mode !== "private") return;
    fetch("/review-wording", {
      cache: "no-store",
      headers: { "X-Review-Key": sessionStorage.getItem("study-key") ?? "" },
    })
      .then(async (r) => {
        if (!r.ok) throw Error();
        const n = await r.json();
        if (!Number.isFinite(n) || n < 0 || n > 100) throw Error();
        set(n.toFixed(2) + "% of the model weight");
      })
      .catch(() => set("weight unavailable"));
  }, [mode]);
  return label ? " (" + label + ")" : null;
}
