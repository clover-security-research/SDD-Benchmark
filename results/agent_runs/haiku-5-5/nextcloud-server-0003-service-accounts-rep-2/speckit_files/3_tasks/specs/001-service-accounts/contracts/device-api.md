# Contract: Device-facing API

**Audience**: scanners, copiers, kiosks, backup jobs and other devices and integrations.
**Base path**: `/ocs/v2.php/apps/service_accounts/api/v1` (OCS, `OCS-APIRequest: true` header required, as for all OCS routes).

## Authentication

| Endpoint | Auth |
|---|---|
| `POST /pair` | None. The device has no token yet. Protected per code (FR-015, FR-018). |
| All other endpoints | HTTP Basic, username = service account name, password = service token. Accepted through the existing app-password authentication path. |

Every authenticated endpoint runs these checks, in order, before doing its work (AGENTS.md: permission checks before the guarded operation):

1. The token is valid and not expired or revoked (refusal: `401`).
2. The account is enabled (refusal: `401`).
3. The instance has service accounts on (refusal: `503`).
4. The endpoint's own rule (Scan to me on, the person allowed, and so on).

Status codes are standard HTTP. OCS envelope is used for JSON bodies.

---

## POST /pair

Pairs a device with a pairing code. FR-014, US3.

**Request** (form or JSON)

| Field | Type | Required | Notes |
|---|---|---|---|
| `account` | string | yes | Service account name. |
| `code` | string | yes | Six digits. |
| `deviceName` | string | yes | 1 to 128 characters. Becomes the token name and `device_name`. |

**Responses**

- `200`: `{ "token": "<token>", "tokenId": <int>, "expires": <unix time>, "scope": <object> }`. The token is returned once (FR-008).
- `400`: malformed request.
- `403`: wrong code. Counts as one attempt against the code (FR-015).
- `403`: code used up, expired, or exhausted, with no more devices allowed. The body does not say which, to avoid leaking code state.
- `503`: service accounts off.

**Rules**
- Concurrent requests for the same code cannot pair more devices than its capacity (FR-017). The implementation uses one conditional update.
- The device token gets the account's default scope and the maximum lifetime (FR-014).
- The fifth wrong attempt uses the code up and notifies managers (FR-015).

---

## GET /me

Returns the account the token belongs to. Used by installers to confirm pairing.

**Response `200`**: `{ "account": "<uid>", "displayName": "<string>", "tokenId": <int>, "expires": <unix time>, "scanToMe": <bool> }`.

---

## POST /scans

Stores a scan into a person's Scans folder. FR-027, US6.

**Request**: `multipart/form-data` (or a raw body with the `Content-Type` of the file and the headers below).

| Field | Type | Required | Notes |
|---|---|---|---|
| `person` | string | yes | Username or badge number (FR-029). |
| `file` | file | yes | Scan file. |
| `fileName` | string | no | Defaults to the uploaded file name. Name collisions get a new name; the existing file is kept (spec US6 scenario 5). |

**Checks, in order (spec US6 scenarios 8 and 9)**
1. Scan to me is on for the account (refusal: `403`).
2. The person resolves to exactly one profile. Unknown or ambiguous identities are refused and nothing is written (FR-030, `404` for unknown, `409` for ambiguous, no file written).
3. If the scope is `groups`, the person is in one of the account's scan groups (refusal: `403`, nothing written).
4. The person can write to their Scans folder (refusal: `403` with a clear error message, spec edge case).

**Responses**
- `201`: `{ "path": "<path in the person's files>", "fileId": <int> }`.
- `403`, `404`, `409`, `503` as above.

**Activity**: each successful upload is recorded against the service account (FR-031).

---

## GET /scans?person=<username or badge>

Lists the five most recent files in the person's Scans folder. FR-027, FR-032.

**Response `200`**

```json
{
  "items": [
    {
      "id": 123,
      "name": "scan-0001.pdf",
      "size": 204800,
      "modified": 1798000000,
      "previewUrl": "<url of a preview for the device>"
    }
  ]
}
```

- At most five items, newest first.
- Only files directly or indirectly inside the person's chosen Scans folder are returned (FR-032).
- Identification rules are the same as for `POST /scans`.

---

## GET /scans/{fileId}?person=<username or badge>

Downloads a listed file so the device can print it again. FR-027, US6 scenario 7.

- `200` with the file content, `Content-Type` from the file.
- `404` if the file is not in the person's Scans folder (FR-032). This is the same response as for a missing file, so the endpoint does not reveal which files exist elsewhere.
- Identification and scope checks are the same as for `POST /scans`.

---

## Rotation through the existing app-password endpoint

An integration holding a service token rotates it through the existing endpoint, unchanged (FR-011):

- `POST /ocs/v2.php/core/apppassword/rotate` (`core/Controller/AppPasswordController.php:164`).
- Response: `{ "apppassword": "<new token>" }`. A rotated token starts a new lifetime.

The integration can also set its own delivery address with its token (FR-019). See management-api.md, `PUT /accounts/{account}/delivery`.
