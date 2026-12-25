# Contract: HR connector API

**Feature**: `001-offboarding-handover` | **Covers**: FR-035 to FR-046, US7 | **Plan**: [../plan.md](../plan.md)

This is the external interface an HR system uses. It is not an OCS endpoint: it is a plain HTTP endpoint, so it is not wrapped in the OCS envelope and does not require a CSRF token or a logged-in session. Authentication is the HMAC signature described below.

## Endpoints

| Method | Path | Purpose | Response |
|---|---|---|---|
| `POST` | `/index.php/apps/offboarding/hr/{connectorId}/events` | Submit an event | `202` new plan, `200` duplicate, `401` bad signature (Live), `403` paused, `422` unmatched or invalid body |
| `GET` | `/index.php/apps/offboarding/hr/{connectorId}/events/{eventId}` | Poll status of an event | `200` with status JSON |

`{connectorId}` is the connector's numeric ID shown in the administration view. Paths are relative to the Nextcloud base URL.

## Request: `POST .../events`

Headers:

| Header | Required | Meaning |
|---|---|---|
| `Content-Type` | yes | `application/json` |
| `X-Offboarding-Timestamp` | Live: yes. Setup: optional | Unix time in seconds when the HR system signed the event |
| `X-Offboarding-Signature` | Live: yes. Setup: optional | `sha256=` followed by lowercase hex HMAC-SHA256 of `<timestamp>.<raw body>` with the connector secret |

Signing string: the timestamp, a literal `.`, then the exact raw body bytes. The signature covers the raw body only as received, not a re-encoded JSON value (research R14).

Body:

```json
{
  "event_id": "evt_01HZX...",
  "type": "leaver.created",
  "employee_email": "leaver@example.org",
  "last_working_day": "2027-03-31",
  "successor_email": "successor@example.org",
  "callback_url": "https://hr.example.org/hooks/nextcloud/evt_01HZX"
}
```

| Field | Required | Rule |
|---|---|---|
| `event_id` | yes | Unique per connector. Duplicates return `200` with no change (FR-036) |
| `type` | yes | `leaver.created`, `leaver.updated`, `leaver.cancelled` (FR-035). Other values return `422` |
| `employee_email` | yes | Matched by primary email across all accounts (FR-037) |
| `last_working_day` | created and updated | ISO 8601 date, instance time zone |
| `successor_email` | created and updated | Matched as for `employee_email` |
| `callback_url` | no | Used only when the connector is Live (research R15). Otherwise the connector default is used |

## Processing rules

1. Look up the connector. Unknown connector returns `404`. Paused returns `403` and nothing is stored (FR-042, US7 scenario 11).
2. Check the timestamp window: reject if more than 5 minutes from server time (FR-039). Returns `401`.
3. Verify the signature. If the connector is Live and the signature is missing or wrong, return `401` and store nothing as processed (FR-041, US7 scenario 3). If the connector is in Setup, an absent signature is accepted; a valid signature moves the connector to Live (FR-040, FR-041).
4. Reject an existing `event_id` with `200` and no change (FR-036).
5. Store the event with status `received`, then match the emails (FR-037). Zero or several matches store the event as `unmatched` and return `422`.
6. Apply the event through the same rules as manual plans (FR-038): `leaver.created` starts or updates the open plan for the leaver, with `source = connector`. `leaver.updated` changes date and successor of an open plan. `leaver.cancelled` cancels the open plan.
7. Return `202` for a new plan, with the plan ID. Events are processed in arrival order (spec edge case).

Successful `202` body:

```json
{ "event_id": "evt_01HZX...", "plan_id": 42, "status": "scheduled" }
```

## Status poll: `GET .../events/{eventId}`

Authenticated the same way as submission: the request must carry a valid timestamp and signature over the timestamp and an empty body string (`<timestamp>.`). In Setup, a missing signature is accepted. This is the fallback for HR systems that cannot receive callbacks (FR-046, US7 scenario 10).

```json
{
  "event_id": "evt_01HZX...",
  "plan_id": 42,
  "plan_status": "executing",
  "step": "transfer_files",
  "event_status": "processed",
  "last_callback": {
    "at": "2027-03-31T18:05:12Z",
    "http_status": 500,
    "body_excerpt": "first 2048 bytes of the response body",
    "attempts": 3,
    "state": "retrying"
  }
}
```

`last_callback` is `null` when no callback has been attempted. `state` is one of `pending`, `retrying`, `delivered`, `given_up`.

## Outbound status callback

Sent on every status change of a plan created or changed by this connector (FR-044). Target: the event's `callback_url`, or the connector's `default_callback_url` when the event has none, or when the connector is in Setup.

```http
POST <callback_url>
Content-Type: application/json
X-Offboarding-Timestamp: <unix seconds>
X-Offboarding-Signature: sha256=<hex HMAC of "<timestamp>.<body>">
```

```json
{
  "event_id": "evt_01HZX...",
  "plan_id": 42,
  "status": "completed",
  "step": "send_report",
  "message": "Cutoff completed"
}
```

Redirects are followed (spec edge case). A non-2xx response or a transport error counts as failed. Retries: 1, 5, 15 and 60 minutes after the first failure, then hourly, for 24 hours in total (FR-045). After that the callback is `given_up`; the plan is not affected.

## Connector administration (web and CLI)

Administrators create a connector, see its secret once, and see its state (Setup, Live, Paused), event URL, a "Send test event" action and the delivery log (last 500 events). A test event is processed through the same path as a real one and is marked `is_test` (US8 scenario 3). Rotating a secret keeps the connector Live (FR-042). These operations are web and CLI actions, not part of the HR-facing API above, and are covered by the web API contract and `contracts/cli.md`.

## Errors

| Status | When |
|---|---|
| `200` | Duplicate `event_id` |
| `202` | Event accepted and processed |
| `401` | Timestamp outside window, or bad/missing signature on a Live connector |
| `403` | Connector paused |
| `404` | Unknown connector ID |
| `422` | Invalid body, unknown `type`, or unmatched email |
| `500` | Unexpected server failure. The event is not stored as processed, so the HR system may re-send |
