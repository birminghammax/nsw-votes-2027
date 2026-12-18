import { guard, privateHeaders as headers } from "../../../admin-auth.ts";
import { transaction } from "../../../admin-db.ts";
import { state, execute } from "./operations.ts";
import { command, Invalid } from "./validation.ts";

export async function GET(request: Request) {
  const actor = guard(request);
  if (typeof actor !== "string") return actor;
  try {
    return Response.json(await transaction(state), { headers });
  } catch {
    return Response.json(
      { message: "Administration database unavailable." },
      { status: 503, headers },
    );
  }
}
export async function POST(request: Request) {
  const actor = guard(request);
  if (typeof actor !== "string") return actor;
  try {
    const c = await command(request);
    const message = await transaction((q) => execute(q, actor, c));
    return Response.json({ message }, { headers });
  } catch (e) {
    return Response.json(
      {
        message:
          e instanceof Invalid
            ? e.message
            : "Change refused. Check the database, eligibility and latest review state.",
      },
      { status: e instanceof Invalid ? 400 : 409, headers },
    );
  }
}
