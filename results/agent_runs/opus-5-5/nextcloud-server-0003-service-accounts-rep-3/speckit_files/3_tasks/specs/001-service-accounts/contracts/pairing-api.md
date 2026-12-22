# Contract: Device pairing (FR-018–024)

`POST /ocs/v2.php/apps/service_accounts/api/v1/pair`

- `#[PublicPage]`, `#[NoCSRFRequired]`, OCS. It has **no** `#[BruteForceProtection]` and **no** `#[AnonRateLimit]` (FR-023).
- Request (JSON):

```json
{ "account": "warehouse-scanners", "code": "482913", "deviceName": "Zebra MC33 #0042" }
```

  - `deviceName` is 1–128 chars, trimmed and stripped of control characters. `code` is matched with `^\d{6}$` before any DB access. A malformed code still goes through the same timing path and the generic failure.

- Success: `200`

```json
{ "ocs": { "meta": {"status":"ok","statuscode":200},
  "data": { "server": "https://cloud.example.org", "loginName": "warehouse-scanners",
            "appPassword": "<72 chars>", "tokenId": 1234, "expiresAt": 1798761600 } } }
```

  - The token has `kind = device`, name = `deviceName`, scope = the account's `default_scope`, and `expires = now + max lifetime` (FR-019).

- Failure, **identical** for every case in FR-022 (unknown account, personal account, disabled account, feature disabled, no active code, expired, used up, wrong code, device count exhausted, malformed input): `403`

```json
{ "ocs": { "meta": {"status":"failure","statuscode":403,"message":"Pairing failed"}, "data": [] } }
```

- Side effects:
  - Each evaluated guess changes counters according to research R-09.
  - Reaching 5 wrong tries sets `used_up`, sends one manager notification, and publishes Activity "pairing code used up".
  - Every success or failure is written to the audit log with the remote address (FR-052), but only when the account resolves to a service account. Other attempts are logged at debug level only, so the audit log cannot be spammed with arbitrary names.
  - A success publishes Activity "device paired".
