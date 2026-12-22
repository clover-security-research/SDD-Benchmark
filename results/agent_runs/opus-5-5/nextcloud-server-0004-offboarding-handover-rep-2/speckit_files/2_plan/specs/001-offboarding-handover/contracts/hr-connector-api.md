# Contract: HR Connector Endpoints (public, signed)

**Audience**: HR systems (SuccessFactors, Workday, Personio, BambooHR, generic) | **Spec**: FR-038…FR-053 | **Research**: R-13…R-16

Plain JSON routes, not OCS, so HR systems need no OCS headers. Controller attributes: `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 60, period: 60)]` (per source IP), plus a per-connector limiter (600/h) and `#[BruteForceProtection(action: 'offboarding_connector')]` for unknown tokens (FR-053).

```text
POST /index.php/apps/offboarding/hr/{connectorToken}/events
GET  /index.php/apps/offboarding/hr/{connectorToken}/events/{eventId}
```

`{connectorToken}` is the 32-character random identifier shown on the admin page (FR-039).

## Authentication

| Header | Value |
|---|---|
| `X-Offboarding-Timestamp` | Unix time in seconds (integer) |
| `X-Offboarding-Signature` | `sha256=` + lowercase hex of `HMAC-SHA256(secret, timestamp + "\n" + METHOD + "\n" + path + "\n" + rawBody)` |
| `Content-Type` | `application/json` (POST) |

- `path` is the URL path as received, starting with `/index.php/apps/offboarding/hr/…`, without the query string. `rawBody` is the exact bytes of the body, and empty for GET.
- The request is rejected if |server time − timestamp| > 300 s (past or future).
- Comparison is constant-time.

**Verification order** (no side effects before step 4):
1. Resolve the connector. Unknown or deleted → `404`, nothing stored, brute-force attempt registered.
2. Rate limits → `429`.
3. Body size > 64 KB → `413`.
4. Paused connector → `403 {"error":"connector_paused"}`, logged as `rejected` (FR-043).
5. Verify the signature and timestamp.
   - **Live**: invalid → `401 {"error":"unauthorized"}`, logged as `rejected`.
   - **Setup**: invalid or missing → stored as a dry run (`signatureValid=false`) → `202 {"status":"dry_run"}`. No plan, no callback (FR-042).
   - **Setup + valid**: the connector becomes `live` (audit entry), then normal processing (FR-043).
6. **Polls (GET)**: an invalid signature → `401` in **every** state (FR-051).

## Event payload

Canonical (preset `generic`). Other presets map their native payloads onto these fields with JSON Pointers (R-16):

```json
{
  "eventId": "SF-2027-000123",
  "type": "leaver.created",
  "leaver": { "email": "ben@example.org" },
  "lastWorkingDay": "2027-02-15",
  "successor": { "email": "ana@example.org" },
  "callbackUrl": "https://hr.example.org/hooks/nextcloud"
}
```

| Field | Required | Rules |
|---|---|---|
| `eventId` | yes | 1–128 chars; idempotency key per connector (FR-044) |
| `type` | yes | `leaver.created` \| `leaver.updated` \| `leaver.cancelled` (after `typeValues` mapping) |
| `leaver.email` | yes | matched per R-15 |
| `lastWorkingDay` | created: yes; updated: optional | `YYYY-MM-DD` or ISO 8601; date part used; cutoff time = admin default |
| `successor.email` | created: yes; updated: optional | matched per R-15 |
| `callbackUrl` | no | used only if it passes the callback policy (FR-049) |

## POST responses (FR-045)

| Situation | HTTP | Body |
|---|---|---|
| Processed; plan created/updated/cancelled | `202` | `{"status":"accepted","planId":42}` |
| Processed; `leaver.cancelled` with no open plan | `202` | `{"status":"accepted","planId":null}` |
| Duplicate `eventId` | `200` | `{"status":"OK","duplicate":true}` |
| Unmatched leaver/successor (0 or >1 eligible) | `202` | `{"status":"unmatched"}`, also sent as a callback |
| Leaver is admin/delegated admin | `202` | `{"status":"needs_review"}` |
| Plan already executing/completed (update/cancel) | `409` | `{"error":"plan_locked","planId":42}` |
| Malformed JSON / missing required field after mapping | `400` | `{"error":"invalid_event","field":"successor.email"}` |
| Bad signature (Live) / stale timestamp | `401` | `{"error":"unauthorized"}` |
| Paused | `403` | `{"error":"connector_paused"}` |
| Unknown connector | `404` | `{"error":"not_found"}` |
| Rate limited | `429` | `{"error":"rate_limited"}` |

The responses never contain user IDs, display names, or anything that tells whether an email exists. `unmatched` doesn't say which side failed; only admins see that in the delivery log.

**Processing semantics**:
- `leaver.created` upserts the plan for the leaver (FR-003, FR-047). An existing manual plan is updated, the source switches to the connector, and the original creator is notified (edge case in the spec).
- `leaver.updated` behaves the same, but only the fields given are changed.
- `leaver.cancelled` cancels the open plan if one exists and the cutoff has not started.
- Immediate effect: a cutoff ≤ now starts at the next scheduler run. HR events need no confirmation (FR-047).

## GET status poll (FR-051)

`200`:

```json
{
  "eventId": "SF-2027-000123",
  "planId": 42,
  "status": "in_handover",
  "step": null,
  "message": "Plan scheduled for 2027-02-15 18:00 Europe/Berlin",
  "lastCallback": { "at": 1802001234, "httpStatus": 200 }
}
```

`status` takes the plan status, or one of the event's `unmatched | needs_review | rejected | received` when there is no plan. `lastCallback` is `null` if there has been no attempt. **The callback response body is never included.** An unknown `eventId` returns `404 {"error":"not_found"}`.

## Callback (outbound, FR-048…FR-050)

The server sends `POST <callbackUrl>` on every status change of a plan that a connector created or last updated, and once for `unmatched`/`needs_review` outcomes.

```json
{ "eventId": "SF-2027-000123", "planId": 42, "status": "completed", "step": 8, "message": "Cutoff completed" }
```

Headers: `Content-Type: application/json`, `X-Offboarding-Timestamp`, `X-Offboarding-Signature`, where the signature uses the same formula with `METHOD=POST` and the callback URL path, so HR can verify that the callback is genuine.

**Destination resolution**: the event's `callbackUrl` if permitted, else the connector's default callback URL, else no callback.

**Permitted** means all of the following:
1. The scheme is `https`, or `http` only with `allowInternal`.
2. The host is in `permittedHosts` (the default callback host is implicit).
3. Unless `allowInternal`, no resolved IP is private, loopback or link-local (`IRemoteHostValidator`).
4. Redirects (3xx) are followed manually, at most 3 hops, and each hop must pass 1–3. Otherwise the attempt is logged with `httpStatus=-1` and a `blockedReason`.

**Success**: any `2xx`. **Retries**: +1, +5, +15, +60 min after the first attempt, then hourly, stopping 24 h after the first attempt (FR-050). Each attempt records its time, status and the first 2 KB of the response in the delivery log only.
