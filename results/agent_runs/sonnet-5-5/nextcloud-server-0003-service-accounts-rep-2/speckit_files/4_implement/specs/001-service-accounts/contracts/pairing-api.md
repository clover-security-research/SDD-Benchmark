# Contract: Device Pairing (public)

`POST /ocs/v2.php/apps/service_accounts/api/v1/pair`

No session and no authentication, so the controller uses `#[PublicPage]` and `#[OpenAPI(scope: ...)]`. It is deliberately **not** annotated with brute-force protection, because the per-code limit replaces the per-address limit (spec Assumptions).

## Request

```json
{ "account": "warehouse-scanners", "code": "493017", "deviceName": "Copier 3rd floor" }
```

- `account`: the account name (uid), up to 64 characters.
- `code`: exactly 6 digits.
- `deviceName`: 1–128 characters, control characters stripped.

## Success: `200`

```json
{ "ocs": { "meta": {"status": "ok", "statuscode": 200}, "data": {
  "loginName": "warehouse-scanners",
  "token": "<secret, shown once>",
  "tokenId": 41,
  "expiresAt": 1774341000
} } }
```

The new token is named after the device, has the account's default scope and the maximum lifetime, and carries `last_confirmed_at = now` (the pairing is the human action).

## Failure: always `401`, one body

```json
{ "ocs": { "meta": {"status": "failure", "statuscode": 401, "message": "Invalid pairing request"}, "data": [] } }
```

The body is identical for all of the following (FR-019):
- unknown account,
- wrong code,
- expired code,
- used-up code,
- device limit reached,
- the feature is off,
- a disabled account.

Timing is kept alike by always running one `IHasher::verify` against a dummy hash when no real code applies.

Malformed input (a non-6-digit code, missing fields) returns `400` before any lookup, which reveals nothing about accounts.

## Semantics

1. Unknown account: dummy verify, then the failure response above.
2. A try is reserved atomically (`failed_attempts + 1`, guarded `failed_attempts < 5`). If no row was updated, the code is used up and the failure is returned.
3. The code is verified. If wrong, the response is the failure above, and on the fifth wrong try the code becomes `used_up`, managers are notified and the audit log gets an entry.
4. If correct, a device slot is claimed atomically (`devices_paired < devices_allowed`, not expired) and the reserved try is refunded in the same transaction. Zero updated rows gives the failure response.
5. The token is issued, the metadata row is stored, and activity plus audit entries are written.

Invariant under any concurrency: wrong tries per code are at most 5 and successful pairings per code are at most `devices_allowed`.
