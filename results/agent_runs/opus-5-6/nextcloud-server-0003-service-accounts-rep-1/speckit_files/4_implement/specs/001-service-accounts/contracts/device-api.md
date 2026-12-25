# Contract: Device and Integration API

Base: `/ocs/v2.php/apps/service_accounts/api/v1`. Requests need the header `OCS-APIRequest: true`. This is a public contract for copier and hub vendors; changes within `v1` must be additive.

Except for pairing, devices authenticate with HTTP Basic (account name and token) or `Authorization: Bearer <token>`.

## Pair a device

`POST /pair` — no authentication

| Field | Rules |
|---|---|
| `account` | Account name |
| `code` | 6 digits; spaces are ignored |
| `deviceName` | 1–128 characters |

`201`:

```json
{ "account": "warehouse-scanners", "token": "…", "tokenId": 812, "expires": 1774776000 }
```

| Status | Meaning |
|---|---|
| 400 | Missing or malformed field; not counted as a wrong try |
| 403 `pairing_failed` | Unknown account, wrong, expired or used-up code, disabled account, or feature off. Same body in every case |
| 429 `too_many_attempts` | 20 wrong tries from this address within an hour |

Only a well-formed wrong code for an active code counts towards its five tries. Every 403 counts towards the address limit.

If the reply is lost, the device counts as paired. Do not retry automatically.

## Own token

| Method and path | Purpose |
|---|---|
| `GET /self` | Account name, display name, description, delivery URL, and this token's id, name, scopes and expiry |
| `POST /ocs/v2.php/core/apppassword/rotate` | Existing endpoint. Returns `{apppassword}`. The old value stops working at once; the expiry is unchanged; a pending server rotation is cancelled |
| `PUT /self/delivery-url` | `{url}` proposes a URL. `202` with `state: "awaiting_confirmation"`; `200` if it is already effective. 5 per hour and account |
| `POST /self/delivery/test` | Test to the effective URL; same limit as for managers |
| `GET /self/delivery/log` | Time, URL, status, duration, reply and `ownToken`. Other tokens are not identified |

`GET /self` never contains managers, groups, other tokens or pairing codes. Tokens limited by scopes can use these endpoints only with the whole-app scope `service_accounts`, as for any app. Rotation works with every scope.

## Deliver a scan

`POST /scans` — `multipart/form-data`; needs file access

| Field | Rules |
|---|---|
| `username` or `badgeNumber` | Exactly one |
| `file` | The document |
| `fileName` | Optional; replaces the name in the upload |

`201`:

```json
{
  "visit": "kq3…", "visitExpires": 1767004200,
  "recipientDisplayName": "Dr. Leyla Aydin",
  "file": { "id": 5512, "name": "Scan 2027-01-14 (2).pdf", "size": 184320, "created": 1767003600 }
}
```

Show `recipientDisplayName`, so that a mistyped name is noticed.

| Status | Meaning |
|---|---|
| 400 | Neither or both identifiers, or no file |
| 403 `recipient_unavailable` | "Cannot receive scans here": unknown, not allowed, opted out, disabled, a service account, or Scan to me is off |
| 403 `file_access_required` | The token has no access to files |
| 413 `too_large` | Upload limit exceeded |
| 429 | More than 10 failed identifications in 10 minutes with this token |
| 503 `busy`, `not_stored` | The scan could not be stored; try again |
| 507 `no_space` | Recipient has no space left |

Nothing is stored unless the reply is 201.

## Recent scans of a visit

| Method and path | Purpose |
|---|---|
| `GET /visits/{visit}/scans` | Up to 5 scans, newest first: `id`, `name`, `size`, `created`, `hasThumbnail` |
| `GET /visits/{visit}/scans/{id}/thumbnail` | PNG or JPEG, at most 256 × 256 |
| `GET /visits/{visit}/scans/{id}/content` | The document, for printing |
| `DELETE /visits/{visit}` | End the visit |

A visit ends 10 minutes after its latest scan. `404` covers an unknown, ended or foreign visit, a file outside it, and a file that was moved, deleted or changed.

Devices should end the visit when the person leaves or the screen times out.
