# Contract: HR connector (external system)

This is the interface an HR system uses. It needs no account on the instance; the connector secret is the only credential. Path and header names were fixed during planning ([research R16](../research.md)).

`{token}` is the connector's random address part, shown to administrators as the *event address*.

## Proof of the secret

Every event and every poll carries:

| Header | Value |
|---|---|
| `X-Offboarding-Timestamp` | Unix time in seconds |
| `X-Offboarding-Signature` | `v1=` + lower-case hex of `HMAC-SHA256(secret, signed string)` |

Signed string, lines joined with `\n`:

```text
v1
<METHOD>                 e.g. POST
<request path>           e.g. /index.php/apps/offboarding/hr/<token>/events
<timestamp>              same value as the header
<hex SHA-256 of the raw request body; of the empty string for a poll>
```

A request is accepted when the signature matches and the timestamp is at most 300 seconds old and at most 60 seconds ahead. After a secret rotation only the new secret is valid.

## Send an event

`POST /index.php/apps/offboarding/hr/{token}/events` · `Content-Type: application/json` · body at most 64 KB.

Canonical fields. A connector's field mapping translates the HR product's field names to these:

| Field | Required | Notes |
|---|---|---|
| `type` | yes | `leaver.created`, `leaver.updated`, `leaver.cancelled` |
| `eventId` | yes | unique per connector, at most 255 characters |
| `employeeEmail` | yes | the leaver |
| `lastWorkingDay` | for created and updated | `YYYY-MM-DD` |
| `successorEmail` | for created and updated | |
| `callbackUrl` | no | used only if it lies within a destination approved for the connector |

Answers:

| Status | Body | When |
|---|---|---|
| `202` | `{"status":"accepted","eventId":"…"}` | valid signature; event processed |
| `202` | `{"status":"duplicate","eventId":"…"}` | valid signature; this event ID was handled before; nothing changed |
| `202` | `{"status":"unmatched","eventId":"…"}` | valid signature; leaver or successor address did not match exactly one eligible account; no plan changed |
| `202` | `{"status":"awaiting_confirmation","eventId":"…"}` | valid signature; the plan needs an instance administrator's confirmation |
| `202` | `{"status":"no_change","eventId":"…","reason":"…"}` | valid signature; update or cancel without an open plan, or after cutoff started |
| `202` | `{"status":"recorded"}` | connector in Setup and no valid signature: stored for field mapping only. No plan, account or outbound request is affected. The body is the same whatever the event contains. |
| `400` | `{"status":"invalid","reason":"…"}` | valid signature; missing or malformed field, unknown type |
| `401` | `{"status":"unauthorized"}` | connector is Live and the signature is missing, wrong, stale or in the future |
| `404` | fixed body | unknown, paused or deleted connector — indistinguishable |
| `413` | fixed body | body too large |
| `429` | fixed body | too many requests for this connector or from this sender |

Answers to a sender without a valid signature never depend on whether an address belongs to an account or whether a plan exists.

Effects of an accepted event: `leaver.created` creates the plan or updates the leaver's open plan; `leaver.updated` changes date or successor of the open plan; `leaver.cancelled` cancels it. The plan then follows every rule of a manual plan, including immediate cutoff for a last working day of today or earlier.

The first validly signed event moves a connector from Setup to Live.

## Poll an event

`GET /index.php/apps/offboarding/hr/{token}/events/{eventId}` — always signed, in every connector state.

`200`:

```json
{
  "eventId": "evt-2027-0042",
  "planId": 12,
  "status": "executing",
  "step": 3,
  "message": "Transferring files",
  "lastCallback": { "attemptedAt": 1802711000, "responseStatus": 503, "responseExcerpt": "first 2 KB at most" }
}
```

`status` is the plan status, or `unmatched`, `invalid`, `awaiting_confirmation` for events without an effective plan. `lastCallback` is `null` if none was attempted. Events of other connectors answer `404`. Without valid proof: `401` in every state; unknown, paused or deleted connector: `404`.

## Status callback

Sent on every status change of a plan created by the connector.

`POST <destination>` with headers `X-Offboarding-Timestamp` and `X-Offboarding-Signature` built as above (method `POST`, path of the destination URL, body hash), so the HR system can verify the origin.

```json
{ "eventId": "evt-2027-0042", "planId": 12, "status": "completed", "step": 8, "message": "Handover completed" }
```

Nothing else is sent.

- **Destination**: the event's `callbackUrl` if it matches an approved destination of the connector (same scheme, host and port; path at or below the approved path); otherwise the connector's default destination. No other address is ever contacted. If neither exists, no callback is sent and polling remains.
- **Redirects** are not followed.
- **Internal addresses** are contacted only when that destination was approved for the connector with the internal flag.
- **Success** is any `2xx`. Otherwise the callback is repeated after 1, 5, 15 and 60 minutes and then hourly, until 24 hours after the first attempt.
