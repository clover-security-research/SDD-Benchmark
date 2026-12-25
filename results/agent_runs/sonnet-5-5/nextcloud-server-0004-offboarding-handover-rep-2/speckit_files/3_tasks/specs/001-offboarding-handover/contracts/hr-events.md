# Contract: HR connector endpoints

Base: `/index.php/apps/offboarding/hr/{connectorToken}` (public routes, no session, no CSRF, rate limited, body ≤ 64 KB).

## Authentication
Headers `X-Offboarding-Timestamp` (unix seconds) and `X-Offboarding-Signature` = hex(HMAC-SHA256(secret, `<timestamp>.<rawBody>`)). Rejected when timestamp older than 300 s or signature invalid (constant-time compare). Setup-state connectors accept unsigned events but flag them as unauthenticated (plans held). First valid signature moves connector to Live.

## POST /events
Request body:
```json
{"eventId":"string","type":"created|updated|cancelled","employeeEmail":"a@x","lastWorkingDay":"2027-02-15","successorEmail":"b@x","callbackUrl":"https://hr.example/cb (optional)"}
```
Field names are mapped from the vendor payload by the connector's field mapping.

| Status | Body | When |
|---|---|---|
| 202 | `{"status":"accepted","planId":123}` | new event processed |
| 200 | `{"status":"duplicate"}` | event id already processed |
| 202 | `{"status":"unmatched"}` | no/ambiguous email match (stored, no plan change) — uniform with accepted shape, no account existence leak |
| 409 | `{"status":"rejected","reason":"cutoff_started"}` | update/cancel after cutoff began |
| 400 | `{"status":"invalid"}` | bad JSON/fields/dates |
| 401 | `{"status":"unauthorized"}` | signature/timestamp failure |
| 404 | `{"status":"unknown"}` | unknown or paused connector (same body) |
| 413 / 429 | | size / rate limit |

## GET /events/{eventId}
Same authentication (signed over `<timestamp>.` + empty body). Returns the callback payload plus `lastAttempt: {time,status,response (≤2KB)}`; 404 if unknown.

## Callback (outgoing)
`POST` to callback URL, JSON `{"eventId","planId","status","step","message"}`, signed the same way with the connector secret. Retried at 1, 5, 15, 60 min, then hourly up to 24 h. Per-event callback hosts must be in the connector allowed-hosts list.
