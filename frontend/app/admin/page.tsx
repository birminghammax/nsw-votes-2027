import { headers } from "next/headers";
import { notFound } from "next/navigation";
import { authenticate } from "../../admin-auth";
import Console from "./Console";
export const metadata = {
  title: "Administration · NSW Votes",
  robots: { index: false, follow: false },
};
export default async function AdminPage() {
  const actor = authenticate(new Headers(await headers()));
  if (!actor) notFound();
  return <Console actor={actor} />;
}
