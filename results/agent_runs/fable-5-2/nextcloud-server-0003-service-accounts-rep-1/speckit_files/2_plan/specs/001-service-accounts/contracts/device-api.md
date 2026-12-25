# Contract: Device and Integration API

Routes called by devices and integrations, not by people.

Base: `/ocs/v2.php/apps/service_accounts/api/v1` · JSON unless stated · `OCS-APIRequest: true`.

## 1. Pairing (no authentication)

`POST /pair`

Request:

```json
{"account": "warehouse-scanners", "code": "493817", "deviceName": "Copier hall 3"}
```

Success `200`:

```json
{"account": "warehouse-scanners", "tokenId": 42, "token": "<value, shown once>", "expiresAt": 1806537600}
```

- The token is named after `deviceName` (cut to 64 characters, control characters removed, always treated as plain text), has the scope and Scan to me permission of the code, and expires at the instance maximum lifetime.

Refusal: always `403` with the same body, whatever the reason (unknown account, not a service account, disabled, feature off, no code, expired, used up, wrong code, capacity reached):

```json
{"message": "Pairing failed"}
```

Guarantees:

- At most five wrong codes are ever compared against one code, and at most `devices` tokens are issued, for any number of simultaneous requests.
- Every refusal counts towards the instance's brute-force protection (action `serviceAccountPairing`); a success does not. Addresses on the instance's brute-force allow list are exempt. When the limit is reached the answer is `429`.
- Malformed input (`code` not six digits, missing fields) gets the same `403`.

## 2. Self-service (authenticated with a service token)

Refused with `403` for any credential that is not a token of a service account (FR-052). All data concerns the caller's own account and own token only.

| Method and path | Purpose |
|---|---|
| `GET /self` | `{account: {uid, displayName, description}, token: {id, name, scopes, scanPermission, expiresAt}, delivery: {confirmed: bool, pending: bool}}` |
| `GET /self/delivery/log?limit=` | Attempts with `attemptedAt`, `destination`, `tokenId`, `status`, `durationMs`. No answer excerpts. |
| `PUT /self/delivery` | Body: `url`. Stores a **pending** request (replacing an earlier one), notifies the managers, answers `202 {"pending": true}`. The address is validated but not used until a manager or admin confirms it. |
| `POST /self/delivery/test` | Sends a test message to the confirmed address; `409` if none is confirmed; shares the per-account hourly limit. |

Nothing else about the account can be read or changed with a service token: no other tokens, no managers, no pairing codes, no settings.

Rotation of the caller's own token uses the existing endpoint, unchanged in shape:

`POST /ocs/v2.php/core/apppassword/rotate` → `{"apppassword": "<new value>"}`. For a service token the name, scope, permissions and expiry date stay as they were.

## 3. Scan to me (service token with the Scan to me permission)

Every route answers `403 {"message": "Not allowed"}` unless the caller is a service token that carries the permission and Scan to me is on for its account and for the instance.

The recipient is given as `recipientType` (`username` or `badge`) and `recipient`.

One generic refusal is used whenever the recipient does not exist, is disabled, is a service account, has opted out, or is not in the account's *who can receive* setting:

`404 {"message": "Recipient not available"}`

### Look up a recipient

`GET /scan/recipient?recipientType=badge&recipient=10482`

`200 {"displayName": "Anna Schmidt"}` – nothing else about the person is returned.

Failed lookups are counted per token; from the fifth within an hour the answer is `429` with `Retry-After`, and the managers are notified when a token passes 20 in an hour.

### Upload a scan

`POST /scan/files?recipientType=username&recipient=anna&fileName=scan-0012.pdf` with the file as request body.

`201 {"id": 913, "fileName": "scan-0012 (2).pdf"}` – `id` is the scan record, not a file id.

- Stored directly in the recipient's Scans folder under a cleaned base name; an existing name gets a numbered suffix; nothing is overwritten.
- Type is detected from the content: PDF, TIFF, JPEG or PNG; otherwise `415`.
- Larger than the instance limit: `413`. Recipient's quota exhausted: `507`. Nothing is written in either case.

### Recent scans

`GET /scan/recent?recipientType=username&recipient=anna`

`200 {"scans": [{"id": 913, "fileName": "scan-0012 (2).pdf", "createdAt": 1798848000, "mimetype": "application/pdf", "size": 48211}]}`

At most the five newest scans that **this token** delivered to **this recipient** in the last 30 minutes and that still exist.

### Fetch again / thumbnail

`GET /scan/files/{id}?recipientType=…&recipient=…` → file content.

`GET /scan/files/{id}/preview?recipientType=…&recipient=…&x=256&y=256` → image.

`{id}` must be a scan record of this token for this recipient within the 30-minute window; anything else is `404`. No other identifier (file id, path) is accepted.
