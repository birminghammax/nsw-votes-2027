// Sydney instants are generated from the same calendar and checked in pytest.
export function health(calendar, now, heartbeat, live) {
  const checked = live?.checked ?? null;
  const last = Date.parse(checked) || 0;
  const closed = now >= Date.parse(calendar.close);
  const next = calendar.slots.find(slot => Date.parse(slot) > now) ?? null;
  const due = calendar.slots.find(slot => Date.parse(slot) > last && Date.parse(slot) <= now) ?? null;
  const overdue = due !== null && now - Date.parse(due) >= 90 * 60_000;
  const stale = !heartbeat || now - heartbeat > 35 * 60_000;
  const status = !live ? "unavailable" : closed ? "closed" : stale ? "monitor delayed" :
    overdue ? "overdue" : due ? "due" : live.partial ? "partial" : "ok";
  return {
    status, checked, updated:live?.updated ?? null, version:live?.version ?? null,
    lastMonitor:heartbeat ? new Date(heartbeat).toISOString() : null,
    next, due, timeZone:"Australia/Sydney",
  };
}
