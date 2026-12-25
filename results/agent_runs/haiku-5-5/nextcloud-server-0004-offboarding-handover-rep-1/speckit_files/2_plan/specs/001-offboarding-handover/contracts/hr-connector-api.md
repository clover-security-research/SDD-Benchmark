# Contract: HR Connector API

**External contract.** HR systems integrate against these paths and headers. They are kept as the spec defines them (spec Assumptions, External interface).

**Base**: `https://<nextcloud>/ocs/v2.php/apps/offboarding/api/v1`

All requests use `OCS-APIRequest: true` and JSON bodies. Public access uses `#[PublicPage]` with `#[AnonRateLimit]`. Authentication is the HMAC scheme below, not a Nextcloud session.

---

## Authentication

| Header | Required | Value |
|--------|----------|-------|
| `X-Nextcloud-HR-Timestamp` | Yes, for signed requests | Unix time in seconds at which the sender created the request. |
| `X-Nextcloud-HR-Signature` | Yes, for signed requests | `sha256=<hex>`, an HMAC-SHA256 over the exact request body (events) or over an empty body (polling), with the connector's secret. |

Rules
- A timestamp more than 5 minutes away from server time is rejected (FR-047).
- The signature comparison is constant time (FR-048).
- Connector state decides whether a missing or invalid signature is accepted (see Connector states below).

### Connector states and signatures

| State | Valid signature | Missing or invalid signature |
|-------|-----------------|------------------------------|
| `setup` | Processed. The first valid one makes the connector `live` (FR-051). | Processed and marked `signature_valid = false` (FR-050). |
| `live` | Processed. | Refused with `401` (FR-051, FR-053). |
| `paused` | Refused with `503` (retryable) (FR-052). | Refused with `503`. |

---

## POST `/hr/{connectorId}/events`

Receives a leaver event (FR-041).

**Request body**

```json
{
  "event_id": "evt_01HZX...",
  "event_type": "leaver.created",
  "leaver_email": "ben@example.com",
  "last_working_day": "2027-02-15",
  "successor_email": "ana@example.com",
  "callback_url": "https://hr.example.com/hooks/offboarding"
}
```

| Field | Required | Notes |
|-------|----------|-------|
| `event_id` | Yes | Unique per connector (FR-042). |
| `event_type` | Yes | `leaver.created`, `leaver.updated` or `leaver.cancelled`. |
| `leaver_email` | Yes | Matched case-insensitively against all accounts, including disabled ones (FR-043). |
| `last_working_day` | `created` and `updated` | ISO date. |
| `successor_email` | `created`, and `updated` when the successor changes | Matched as above. |
| `callback_url` | No | Overrides the connector default (FR-055). |

Field names come from the connector's `field_mapping`. The names above are the canonical names after mapping.

**Responses**

| Status | When | Body |
|--------|------|------|
| `202` | Event matched to a plan (created or updated). | `{"event_id": "...", "plan_id": 12, "processing_status": "processed"}` |
| `202` | Event stored as `unmatched`. | `{"event_id": "...", "plan_id": null, "processing_status": "unmatched", "reason": "..."}` |
| `200` | Duplicate `event_id` for this connector; no change made (FR-042, FR-046). | `{"event_id": "...", "processing_status": "duplicate"}` |
| `400` | Malformed body or missing required field. | OCS error |
| `401` | Live connector; missing or invalid signature; or timestamp older than 5 minutes (FR-047, FR-051). | OCS error |
| `409` | A `leaver.updated` or `leaver.cancelled` for a plan whose cutoff has started (FR-045, Edge Cases). The event is recorded as `refused` with the reason. | OCS error with `reason` |
| `503` | Connector paused (FR-052). Retryable. | OCS error |

**Idempotency**: a repeated `event_id` gets `200` even when its body differs. The first processed content wins (spec Edge Cases).

---

## GET `/hr/{connectorId}/events/{eventId}`

Polling endpoint (FR-058). Authenticated with the same timestamp rule and a signature over an empty body.

**Response `200`**

```json
{
  "event_id": "evt_01HZX...",
  "plan_id": 12,
  "status": "in_handover",
  "step": null,
  "message": null,
  "last_callback": {
    "at": "2027-02-14T10:03:12Z",
    "http_status": 500,
    "body": "first 2 KB of the response"
  }
}
```

- `status` and `step` are the same values as in the callback payload below.
- `last_callback` is `null` if no callback was attempted yet.
- `404` if the event does not exist for this connector.

---

## Outbound callback (to the HR system)

Sent on every status change of a plan created by a connector (FR-055).

**Request**: `POST <callback_url>` with `Content-Type: application/json`.

```json
{
  "event_id": "evt_01HZX...",
  "plan_id": 12,
  "status": "failed",
  "step": "transfer_files",
  "message": "Transfer of one file was refused. Retry from this step in the administration settings."
}
```

| Field | Notes |
|-------|-------|
| `status` | One of `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed`. |
| `step` | Current or failed cutoff step; `null` before cutoff. |
| `message` | Short, human-readable text. Never contains personal folder names or note text (FR-010, FR-025). |

**Retries** (FR-056): attempts at 1, 5, 15 and 60 minutes after the first failed attempt, then hourly. Retries stop 24 hours after the first attempt. The event is then marked `callback_state = failed`, and the HR system can still poll (User Story 8, AS 9 and Edge Cases).

**Network** (FR-057): local-network addresses are allowed and redirects are followed.

**Sender rules**: The payload is fixed. Callbacks carry no other plan or user data (spec Assumptions, Callback address validity).
