"use client";
import { useEffect, useState } from "react";
export function Countdown({ initial }: { initial: number }) {
  const [now, set] = useState(initial);
  useEffect(() => {
    const timer = setInterval(() => set(Date.now()), 30000);
    return () => clearInterval(timer);
  }, []);
  const date = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Australia/Sydney",
  }).format(now);
  const days = (Date.UTC(2027, 2, 13) - Date.parse(date)) / 86400000;
  return (
    <strong>
      {days > 0
        ? days + " day" + (days === 1 ? "" : "s") + " to go"
        : days === 0
          ? "Election day"
          : "Polling day has passed"}
    </strong>
  );
}
