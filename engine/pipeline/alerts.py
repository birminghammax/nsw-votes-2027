"""Plain-text Resend notifications. No credentials or payloads in logs."""
from decimal import Decimal
from hashlib import sha256
import logging
import os
import re

import httpx

from .report import ELIGIBLE, PROBABILITIES, OUTCOMES, TITLE

LOG = logging.getLogger(__name__)


def _send(key, subject, body):
    token = os.getenv("RESEND_API_KEY", "").strip()
    sender = os.getenv("RESEND_FROM", "").strip()
    recipients = [s.strip() for s in os.getenv("ADMIN_EMAILS", "").split(",")]
    if (os.getenv("ENABLE_EMAIL") != "true" or not token
            or not all(re.fullmatch(r"[^@\s,]+@[^@\s,]+", address)
                       for address in [sender, *recipients])):
        LOG.warning("Email disabled or incompletely configured. Skipping %s", subject)
        return False
    identity = sha256(f"{key}/{subject}".encode()).hexdigest()
    try:
        response = httpx.post("https://api.resend.com/emails", timeout=10,
                              headers={"Authorization": f"Bearer {token}", "Idempotency-Key": identity},
                              json={"from": sender, "to": recipients, "subject": subject, "text": body})
        response.raise_for_status()
    except (httpx.HTTPError, ValueError, UnicodeError):
        LOG.error("Unable to deliver %s", subject)
        return False
    return True


def digest(key, text):
    return _send(key, TITLE, text)


def failure(key):
    return _send(key, "NSW Votes pipeline failure",
                 f"Check the workflow logs for {key} and confirm the latest valid publication.")


def threshold(q, key, configured=None):
    rows = q(f"""SELECT f.id, {PROBABILITIES} FROM publications p
        JOIN forecasts f ON f.id=p.forecast_id JOIN simulations s USING(forecast_id)
        WHERE {ELIGIBLE} AND kind='ELECTION_DAY'
        ORDER BY p.published_at DESC, f.id DESC LIMIT 2""")
    if len(rows) < 2:
        return False
    limit = Decimal(str(configured or os.getenv("ALERT_THRESHOLD_PP") or "5"))
    if not 0 < limit <= 100:
        raise ValueError("invalid probability alert threshold")
    lines = []
    for name, a, b in zip(OUTCOMES, rows[0][1:], rows[1][1:], strict=True):
        change = (Decimal(str(a)) - Decimal(str(b))) * 100
        if abs(change) >= limit:
            lines.append(f"{name} {change:+.2f} percentage points")
    if not lines:
        return False
    return _send(f"forecast/{rows[0][0]}", "NSW election-day probability alert",
                 "Change since the previous publication\n" + "\n".join(lines))
