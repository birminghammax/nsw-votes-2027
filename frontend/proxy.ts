import { NextResponse } from "next/server";
import { guard, privateHeaders } from "./admin-auth";

export const config = { matcher: ["/admin/:path*", "/api/admin/:path*"] };

export function proxy(request: Request) {
  const result = guard(request);
  return typeof result === "string"
    ? NextResponse.next({ headers: privateHeaders })
    : result;
}
