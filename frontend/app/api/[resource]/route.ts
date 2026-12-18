import { getData, getBoundaries, getDraws } from "../../data";
export const dynamic = "force-dynamic";
export async function GET(
  request: Request,
  { params }: { params: Promise<{ resource: string }> },
) {
  const { resource } = await params;
  const json = (value: unknown, status = 200) =>
    Response.json(value, { status, headers: { "Cache-Control": "no-store" } });
  try {
    if (resource === "boundaries") return json(await getBoundaries());
    if (resource === "draws") {
      const id = new URL(request.url).searchParams.get("id") ?? "";
      if (!/^\d{1,18}$/.test(id))
        return json({ error: "Invalid publication" }, 400);
      const draws = await getDraws(id);
      return json(draws, draws ? 200 : 404);
    }
    if (
      ![
        "overview",
        "forecast",
        "history",
        "polls",
        "districts",
        "sources",
        "reports",
      ].includes(resource)
    )
      return json({ error: "Unknown resource" }, 404);
    const data = await getData();
    switch (resource) {
      case "overview":
        return json(data);
      case "forecast":
      case "history":
      case "polls":
      case "districts":
      case "sources":
      case "reports":
        return json({ demo: data.demo, [resource]: data[resource] });
      default:
        return json({ error: "Unknown resource" }, 404);
    }
  } catch {
    return json({ error: "Public data unavailable" }, 503);
  }
}
