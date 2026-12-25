# Contract: HR connector API

Base: `/ocs/v2.php/apps/offboarding/api/v1/hr/{connectorId}`. These routes are unauthenticated by session (`#[PublicPage]`, `#[NoCSRFRequired]`) and are authenticated only by the HMAC signature. They are rate limited per connector.

## Signature headers
- `X-Nextcloud-HR-Timestamp`: Unix seconds.
- `X-Nextcloud-HR-Signature: sha256=<hex>`: `HMAC-SHA256(secret, "<timestamp>.<raw body>")` for POST. For GET the signed string is `"<timestamp>.<eventId>"`.
- The timestamp must be within 300 seconds of the server clock.

## POST /events
Body (JSON):
```json
{
  "event_id": "string, required, unique per connector",
  "type": "leaver.created | leaver.updated | leaver.cancelled",
  "employee_email": "string, required",
  "last_working_day": "YYYY-MM-DD, required for created/updated",
  "successor_email": "string, required for created",
  "callback_url": "string, optional"
}
```

| Case | Response |
|---|---|
| New valid event, Live (or Setup with valid signature) | `202` `{"event_id", "plan_id" \| "event_ref"}` |
| Duplicate `event_id` | `200`, no change, logged `duplicate` |
| Missing or invalid signature, or stale timestamp, connector Live | `401`, nothing stored or processed |
| Missing or invalid signature, connector Setup | `202` with no plan details; stored as `received`; no processing |
| Connector paused | `503`/`403` refusal, nothing processed (stored status not changed) |
| Connector deleted | `404` |
| Malformed body | `400` |
| Unmatched, ambiguous or protected account | `202` with `event_ref`; logged `unmatched` with reason; no plan |

## GET /events/{eventId}
Requires a valid signature, including for Setup connectors (no unsigned answers).
```json
{
  "event_id": "...", "plan_id": 12, "status": "in_handover", "step": null, "message": "...",
  "last_attempt": {"at": 1771000000, "http_status": 500, "body": "first 2048 bytes"}
}
```
`404` when the event is unknown, `401` when the signature is invalid.

## Callback (outbound)
`POST <callback_url>` with JSON `{event_id, plan_id, status, step, message}` on every status change. Destination host must be in the connector's allowed hosts. Redirects are followed only to allowed hosts. Retry after 1, 5, 15, 60 minutes, then hourly, up to 24 hours after the first failure. Outbound requests carry the same signature headers, computed with the connector secret, so the HR system can verify the sender.

## Admin endpoints (session-authenticated, admins and offboarding admins only)
- `GET/POST /ocs/v2.php/apps/offboarding/api/v1/connectors`, `GET/PUT/DELETE .../connectors/{id}`
- `POST .../connectors/{id}/rotate-secret` (the new secret is returned once)
- `POST .../connectors/{id}/pause`, `POST .../connectors/{id}/resume`
- `GET .../connectors/{id}/events` (delivery log), `POST .../connectors/{id}/events/{eventRowId}/release`, `POST .../connectors/{id}/test-event` (creates no plan)
