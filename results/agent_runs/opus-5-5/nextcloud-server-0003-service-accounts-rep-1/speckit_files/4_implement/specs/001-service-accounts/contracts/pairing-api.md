# Contract: Device Pairing (unauthenticated)

`POST /ocs/v2.php/apps/service_accounts/api/v1/pair`

Attributes: `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit(limit: 120, period: 60)]`. There is deliberately **no** `#[BruteForceProtection]` (FR-024); the per-code limit protects the code.

## Request

Headers: `OCS-APIRequest: true`, `Content-Type: application/json`.

```json
{
  "account": "warehouse-scanners",
  "code": "482913",
  "deviceName": "Zebra MC33 #0042"
}
```

| Field | Rules |
|---|---|
| `account` | Required string ≤ 64 |
| `code` | Required; exactly 6 ASCII digits. Anything else counts as a wrong code if the account has an active code. |
| `deviceName` | Optional. Trimmed, control characters removed, truncated to 128 chars. Empty means `"Paired device"`. |

## Success: `200`

```json
{ "ocs": { "meta": {"status":"ok","statuscode":200}, "data": {
  "server": "https://cloud.example.com",
  "loginName": "warehouse-scanners",
  "token": "<72-char secret>",
  "tokenId": 4711,
  "expiresAt": "2027-03-12T10:00:00+00:00",
  "scope": null
}}}
```

- The token gets the account's `default_scope` and `expires = now + max_token_lifetime_days`, and is named after the device.
- The client authenticates afterwards with HTTP Basic `loginName:token` or `Authorization: Bearer <token>`.

## Failure: always the same `403`

```json
{ "ocs": { "meta": {"status":"failure","statuscode":403,"message":"Pairing failed"}, "data": [] } }
```

The same response is returned for all of these:
- unknown account
- not a service account
- disabled account
- feature disabled
- no active code
- expired code
- used-up or exhausted code
- wrong code
- the last device slot was taken concurrently

A malformed JSON body or missing fields return `400` without touching any counter.

## Concurrency guarantees (SC-006)

- With `max_devices = N`, at most N successful responses are returned in total, across any number of parallel requests.
- At most 5 wrong codes are counted. After the 5th, no request succeeds, even with the correct code, and managers get exactly one `pairing_used_up` notification.
- Implemented with conditional `UPDATE`s whose affected-row count decides the outcome (research R5).

## Audit

Every attempt dispatches `CriticalActionPerformedEvent`:
- `service_accounts.pairing.succeeded`, with account, token id, device name and remote address;
- `service_accounts.pairing.failed`, with the submitted account name, a reason code (internal only, never returned) and the remote address.

Codes are never logged.
