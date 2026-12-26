# Contract: HR Connector API (external, unauthenticated transport, signed requests)

Audience: HR systems. Base: `https://<host>/index.php/apps/offboarding/hr/{token}` where `{token}` is the connector's random identifier shown in the admin section. Requests and responses are JSON (`application/json`), no OCS envelope, no cookies, no CSRF token.

Related: [research.md](../research.md) R-26 – R-31, [data-model.md](../data-model.md).

## Authentication

| Header | Value |
|---|---|
| `X-Offboarding-Timestamp` | Unix time in seconds |
| `X-Offboarding-Signature` | `v1=` + lowercase hex of `HMAC-SHA256(secret, string-to-sign)` |

```text
string-to-sign = "v1" LF timestamp LF METHOD LF canonical-target LF sha256hex(raw-body)
canonical-target = "/hr/{token}/events"                      (POST event)
                 | "/hr/{token}/events/{reference}"          (GET status)
                 followed by "?" + raw query string if one is present
raw-body        = exact bytes received; empty string for GET
```

A request is authenticated when the signature matches and the timestamp is at most 300 s old and at most 30 s ahead of server time.

| Connector condition | Unsigned or wrongly signed `POST …/events` | Signed `POST …/events` | `GET …/events/{reference}` |
|---|---|---|---|
| Setup, within allowance | recorded as sample, **no effect** | processed; connector becomes Live | signature always required |
| Setup, allowance expired | `401` | processed; connector becomes Live | signature required |
| Live | `401` | processed | signature required |
| Paused | `401` | `401` | `401` |
| Unknown or deleted | `401` | `401` | `401` |

Every `401` has the same status, headers and body: `{"error":"unauthorized"}`. Repeated failures from one address are delayed and eventually answered with `429`.

Limits: body ≤ 65 536 bytes (`413` otherwise); `Content-Type: application/json` (`415` otherwise). `413`/`415`/`400` are returned only after the request would otherwise have been accepted, so they do not reveal whether a connector exists.

## POST `/events`

Body (canonical field names; a connector's field mapping may read them from other paths):

| Field | Required | Notes |
|---|---|---|
| `event_id` | yes | ≤ 128 characters; idempotency key per connector |
| `type` | yes | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| `leaver_email` | yes | or the leaver's account ID when the connector matches by identifier |
| `successor_email` | for created / updated | as above |
| `last_working_day` | for created / updated | `YYYY-MM-DD` unless the mapping defines another format |
| `callback_url` | no | used only if its origin is approved for the connector |

Responses:

| Status | Body | Meaning |
|---|---|---|
| `202` | `{"status":"accepted","reference":"<ref>"}` | stored; processed within 5 minutes. Also the answer to an unsigned Setup sample (which is never processed). |
| `200` | `{"status":"duplicate","reference":"<ref>"}` | this `event_id` was received before; nothing is done. Only returned to authenticated requests; unsigned samples always get the `202` shape. |
| `400` | `{"error":"invalid_event","detail":"<field>"}` | malformed JSON, missing field after mapping, unknown type. Recorded; no plan change. |
| `401` | `{"error":"unauthorized"}` | see table above |

The acknowledgement never states whether an e-mail address matched an account and never contains a plan ID.

Processing outcomes (visible by polling, callback and in the delivery log): `processed`, `unmatched`, `conflict` (the leaver's open plan was not created by this connector), `rejected_admin_leaver`, `invalid`.

A connector can update or cancel only plans it created. `leaver.created` for a leaver whose open plan belongs to this connector is treated as an update.

## GET `/events/{reference}`

Response `200`:

```json
{
  "event_id": "…",
  "outcome": "processed",
  "plan_id": 42,
  "status": "in_handover",
  "step": 0,
  "message": "plan created",
  "last_callback": {
    "attempted_at": 1798300000,
    "status_code": 200,
    "response": "first 2048 bytes at most"
  }
}
```

`plan_id`, `status`, `step` are `null` until a plan exists. `last_callback` is `null` if none was attempted. An unknown reference, or one belonging to another connector, gives `404 {"error":"not_found"}` to an authenticated caller.

## Callbacks (server → HR system)

Sent on every status change of a plan created by the connector, with `POST`, `Content-Type: application/json`, and the same two signature headers (`canonical-target` = path and query of the callback URL).

```json
{
  "event_id": "…",
  "plan_id": 42,
  "status": "executing",
  "step": 3,
  "message": "transferring files"
}
```

- Destination: the event's `callback_url` if its origin (scheme, host, port) is in the connector's approved list; otherwise the connector's default callback address. Nothing is ever sent elsewhere.
- Redirect responses are not followed and count as failures.
- Success = any `2xx`. Otherwise retried after 1, 5, 15 and 60 minutes, then hourly, until 24 hours after the first attempt.
- `message` comes from a fixed vocabulary. Callbacks never contain file names, folder names or any personal-folder detail.

## Test event

*Send test event* in the admin section runs mapping, matching and one callback with `"type":"test"`; it never creates or changes a plan.
