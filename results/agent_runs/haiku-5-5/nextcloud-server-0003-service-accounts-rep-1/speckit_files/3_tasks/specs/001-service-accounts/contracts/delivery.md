# Contract: Token delivery (outgoing to the integration)

**Feature**: `001-service-accounts` | **Producer**: the instance, after a rotation or a manager's test delivery | **Consumer**: the integration's endpoint at the account's delivery address.

## Request

- Method: `POST`
- URL: the account's delivery address, as set by a manager or by the integration (FR-021).
- Headers: `Content-Type: application/json`, `User-Agent: Nextcloud Service Accounts` (no instance or customer identifier).
- Timeout: 10 seconds (FR-026). A timeout counts as a failed attempt.
- Redirects: followed up to 3 times (FR-026). A redirect loop or a fourth redirect is a failed attempt.
- Addresses on the customer's internal network are allowed (FR-026).

Body:

```json
{
  "event": "token.rotated",
  "account": "warehouse-scanners",
  "token": {
    "id": 61,
    "value": "<new token, shown only in this delivery>",
    "expiresAt": "2027-03-24T09:00:00Z"
  },
  "sentAt": "2026-12-24T09:00:00Z"
}
```

- `event` is `token.rotated` for a rotation and `delivery.test` for a manager's test delivery (FR-024). A test delivery carries a sample value that is not a working credential.
- The token value is sent only in this request. It is stored encrypted until delivery succeeds (research R8).

## Response handling

| Response | Outcome | Next step |
|----------|---------|-----------|
| 2xx (any, FR-023) | `success` | Previous token invalidated; pending rotation cleared |
| 3xx followed to a 2xx within 3 redirects | `success` | As above |
| Other 3xx, 4xx, 5xx, timeout, connection error | `failed` | Retry with increasing waits |
| 24 hours of failures | `gave_up` | Managers notified; activity entry; new token discarded; previous token keeps working until its own expiry (FR-023, FR-027) |

The attempt is logged with time, URL, HTTP status (empty on timeout), duration, and the first 4 KB of the response body (FR-025). Longer bodies are cut at 4 KB before they are stored.

## Retry schedule

Increasing waits from the first failure: 1, 5, 15 and 60 minutes, then hourly, until the 24-hour window closes (research R8). The schedule is an implementation default; the spec requires only "increasing waits for 24 hours".

## Guarantees

- The previous token keeps working until the new one is delivered or the window closes (FR-023, SC-006).
- A rotation is delivered within 1 hour of rotation when the endpoint is reachable (SC-006).
- No delivery is sent after the account is disabled, and a pending rotation is discarded (edge case).
