import { timingSafeEqual, createHash } from "node:crypto";

export const privateHeaders = {
  "Cache-Control": "private, no-store",
  "X-Robots-Tag": "noindex, nofollow",
  "Referrer-Policy": "no-referrer",
};

export function authenticate(headers: Headers): string | null {
  const user = process.env.ADMIN_USER;
  const secret = process.env.ADMIN_PASSWORD;
  const origin = process.env.ADMIN_ORIGIN;
  if (
    !user ||
    !/^[a-zA-Z0-9@._+-]{1,128}$/.test(user) ||
    !secret ||
    !/^[!-~]{32,256}$/.test(secret) ||
    !origin
  )
    return null;
  let url: URL;
  try {
    url = new URL(origin);
  } catch {
    return null;
  }
  if (
    origin !== url.origin ||
    headers.get("host") !== url.host ||
    (url.protocol !== "https:" &&
      !(
        url.protocol === "http:" &&
        ["localhost", "127.0.0.1"].includes(url.hostname)
      ))
  )
    return null;
  const hash = (s: string) => createHash("sha256").update(s).digest();
  const expected =
    "Basic " + Buffer.from(user + ":" + secret).toString("base64");
  return timingSafeEqual(
    hash(headers.get("authorization") ?? ""),
    hash(expected),
  )
    ? user
    : null;
}

export function guard(request: Request) {
  const actor = authenticate(request.headers);
  if (!actor)
    return new Response("Administrator authentication required", {
      status: 401,
      headers: {
        ...privateHeaders,
        "WWW-Authenticate": 'Basic realm="NSW Votes admin"',
      },
    });
  if (
    request.headers.get("sec-fetch-site") === "cross-site" ||
    (!["GET", "HEAD"].includes(request.method) &&
      (request.headers.get("origin") !== process.env.ADMIN_ORIGIN ||
        request.headers.get("x-nsw-admin") !== "1"))
  ) {
    return new Response("Forbidden", { status: 403, headers: privateHeaders });
  }
  return actor;
}
