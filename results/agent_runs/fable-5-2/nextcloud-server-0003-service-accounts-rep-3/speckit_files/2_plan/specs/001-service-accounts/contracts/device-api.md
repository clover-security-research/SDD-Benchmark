# Contract: Device and integration API

Routes used by devices and scripts. Base path:

```text
/ocs/v2.php/apps/service_accounts/api/v1
```

Standard OCS envelope, `OCS-APIRequest: true`. Except for pairing, requests authenticate with a service token (HTTP Basic with the account name and the token, or `Authorization: Bearer <token>`).

All routes except pairing are refused with `404` unless the caller is a service account authenticated with one of its own tokens.

## 1. Pairing (no credential)

```text
POST /pair
```

Body:

```json
{ "account": "warehouse-scanners", "code": "493817", "deviceName": "Zebra MC33 #0042" }
```

Success `200`:

```json
{
  "account": "warehouse-scanners",
  "token": "<secret, shown once>",
  "tokenId": 4712,
  "expiresAt": 1806019200
}
```

Refusal `403`, always this body, whatever the cause (unknown account, disabled account, feature off, no active code, used-up, expired or replaced code, wrong code, device limit reached):

```json
{ "message": "Pairing failed" }
```

Other answers: `400` when `deviceName` is empty after cleaning or `code` is not 6 digits (decided before any account lookup, so it reveals nothing); `429` when the source address exceeds 120 attempts in 10 minutes.

Guarantees:

- A code pairs at most its number of devices, and stops working after 5 wrong tries, under any number of simultaneous requests.
- There is no lockout by source address beyond the rate limit; a wrong code from one device does not block other devices at the same site.
- `deviceName` is trimmed, stripped of control characters and limited to 64 characters. It becomes the token's name.
- The token has the scope chosen for the code and expires after the maximum token lifetime.

## 2. Token rotation by the integration (existing call)

```text
POST /ocs/v2.php/core/apppassword/rotate      → { "apppassword": "<new secret>" }
```

Unchanged. For a service token the new secret replaces the old one immediately, the expiry date stays as it was, and a secret waiting for automatic delivery is dropped.

## 3. Self-service

Scope: `service_accounts:self:manage` (included in *Everything this account can reach*). Always limited to the caller's own account; no route takes an account name. No response contains a token secret.

| Method and path | Behaviour |
|---|---|
| `GET /self` | `{ uid, displayName, description, enabled, token: { id, name, scopes, expiresAt, lastRotatedAt }, delivery: { url, proposedUrl, enabled }, scanToMe: bool }` |
| `GET /self/delivery-log?limit=&offset=` | Log entries as in the management API. |
| `POST /self/delivery-url` | Body `url`. Stores a **proposal**. `202` `{ "state": "pending" }`. Managers are notified. Nothing is sent to the URL and the confirmed URL is unchanged until a manager or instance admin confirms. `400` with the same reasons as the management route; `403` when delivery or the feature is off. Limited to 5 per hour per account. |
| `POST /self/test-delivery` | Sends the test payload to the confirmed URL. Returns the log entry. `400` without a confirmed URL. Limited to 5 per 5 minutes per account. |

## 4. Scan to me

Scope: `service_accounts:scan:deliver` (included in *Everything this account can reach*).

The person is named either by `recipient` (username) or by `badge` (badge number, whole value, exact match). Exactly one of the two is given.

Generic refusal for every scan route, `404`, always this body — when Scan to me or the feature is off, the person is unknown, disabled, a service account, not among those who can receive, or the badge number matches nobody or more than one person:

```json
{ "message": "Not available" }
```

### Upload

```text
POST /scan?recipient=<username>&filename=<name>
POST /scan?badge=<number>&filename=<name>
Content-Type: application/pdf | image/jpeg | image/png | image/tiff
<raw file bytes>
```

Success `201`:

```json
{ "id": 9001, "name": "Referral_2027-01-20.pdf", "size": 482113, "time": 1800403200, "recipientDisplayName": "Dr. Aydin" }
```

- `id` identifies the delivery record and is the only handle for the routes below. It is not a file id.
- `recipientDisplayName` lets the device show who received the scan.
- The stored name is a safe base name; on a collision a suffix is added and the final name is returned. Existing files are never overwritten.

Errors: `415` content is not an accepted scan format (decided from the content); `413` larger than the allowed size; `507` recipient's quota would be exceeded; `429` rate limit per token or per recipient. Nothing is written in any of these cases.

### Recent scans

```text
POST /scan/recent        body: { "recipient": "…" } or { "badge": "…" }
```

`200`: at most 5 entries, newest first, each a scan **this token** delivered to **this person** in the last 30 minutes:

```json
[{ "id": 9001, "name": "Referral_2027-01-20.pdf", "size": 482113, "time": 1800403200,
   "thumbnail": "/ocs/v2.php/apps/service_accounts/api/v1/scan/9001/thumbnail" }]
```

The person is sent in the body so that usernames and badge numbers do not appear in URLs.

### Download and thumbnail (Print again)

```text
GET /scan/{id}/download
GET /scan/{id}/thumbnail
```

Served only if record `id` was created by the calling token within the last 30 minutes and the file still exists in the recipient's files. Anything else, including a valid id of another token, an older record, or any file id or path, is the generic `404`. A download records an Activity entry for the recipient.

There is no route to list, search or read badge numbers, and none that addresses a person's files by path or file id.
