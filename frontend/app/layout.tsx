import "./globals.css";
import type { ReactNode } from "react";

export const metadata = {
  title: "NSW Votes 2027 — The Road to 47",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en-AU"><body>{children}</body></html>;
}
