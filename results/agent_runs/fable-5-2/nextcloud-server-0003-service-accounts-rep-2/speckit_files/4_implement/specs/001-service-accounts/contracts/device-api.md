# Contract: Device and integration API

Base `/ocs/v2.php/apps/service_accounts/api/v1`. All requests send `OCS-APIRequest: true`.
Except for pairing, requests authenticate with a service token: HTTP Basic (`<account name>:<token>`) or
`Authorization: Bearer <token>`.

No route in this document can manage a service account, list other tokens, or reach another account.

## 1. Pairing (no authentication)

`POST /pair`

Request body:

| Field | Type | Rules |
|---|---|---|
| `account` | string | Account name |
| `code` | string | 6 digits |
| `deviceName` | string | 1–128 characters, stored and shown as plain text |

Success `200`:

```json
{ "account": "warehouse-scanners", "token": "<secret>", "tokenId": 4711, "expiresAt": "2027-04-20T09:00:00+00:00" }
```

The token is named after `deviceName`, has the scope stored with the code and the maximum lifetime.

Failure:

| Status | When | Body |
|---|---|---|
| `403` | Unknown account, disabled account, feature off, no active code, expired code, used-up code, device allowance reached, wrong code | Always the same: `{"error": "pairing_failed"}` |
| `400` | A field is missing or malformed (checked before anything is looked up) | `{"error": "invalid_request"}` |
| `429` | Throttled (per address, per account name, or instance-wide) | Standard OCS throttling answer |

Guarantees: a code never yields more tokens than its device allowance; after the fifth wrong try no further
try is evaluated, including the correct code; these hold for any number of simultaneous requests.

## 2. Self-service (service token)

| Verb | Path | Scope needed | Behaviour |
|---|---|---|---|
| GET | `/self` | none (any token of the account) | `account` (name, display name), `token` (`id`, `name`, `scopes`, `expiresAt`, `deviceName`) — this token only |
| POST | `/self/token/rotate` | none | New secret for this token: `{ "token": "<secret>" }`. Scope and expiry unchanged; a pending automatic rotation of this token is dropped. The core route `POST /ocs/v2.php/core/apppassword/rotate` keeps working with the same guarantees |
| PUT | `/self/destination` | `service_accounts:self:delivery` or full access | Body `url`. Checked like a manager's destination, then stored as **pending**; nothing is sent there until a manager or admin approves. `202` with `{ "state": "pending" }` |
| POST | `/self/destination/test` | same | Test delivery to the **active** destination only; `409` if none is active. 5 per 10 minutes per account |
| GET | `/self/delivery-log` | same | Entries with `time`, `status`, `durationMs` only |

## 3. Scan to me (service token with scope `service_accounts:scan:write` or full access)

`recipient` is a username or `badge:<number>`.

| Verb | Path | Behaviour |
|---|---|---|
| POST | `/scan/recipient` | Body `recipient`. `200 { "displayName": "Dr. Aydin" }` and nothing else about the person. 30 per minute per token |
| POST | `/scan` | `multipart/form-data` with `recipient`, `file` and optional `filename`. `201 { "id": 9001, "name": "Referral_2027-01-20.pdf", "displayName": "Dr. Aydin" }` |
| GET | `/scan/recent?recipient=…` | At most 5 scans that **this token** delivered to that person in the last 15 minutes: `id`, `name`, `size`, `deliveredAt`, `hasPreview` |
| GET | `/scan/{id}/preview?x=&y=` | Thumbnail of one of those scans |
| GET | `/scan/{id}/download` | Content of one of those scans (*Print again*) |

`id` is the scan-delivery id, not a file id.

Failure:

| Status | `error` | When |
|---|---|---|
| `404` | `recipient_unavailable` | Scan to me off for the account or instance, unknown person, disabled, service account, opted out, outside the allowed groups, unknown badge — indistinguishable |
| `404` | `not_found` | `id` not delivered by this token, older than 15 minutes, or file gone |
| `413` | `too_large` | Above the configured maximum; body gives the limit |
| `415` | `type_not_allowed` | Content is not PDF, JPEG, PNG or TIFF |
| `507` | `storage_full` | Recipient's quota exhausted |
| `429` | | Lookup limit exceeded |

Guarantees: nothing is overwritten (a suffix is added); the stored name contains no path; the device receives
no path, no folder listing and no file id of the recipient.
