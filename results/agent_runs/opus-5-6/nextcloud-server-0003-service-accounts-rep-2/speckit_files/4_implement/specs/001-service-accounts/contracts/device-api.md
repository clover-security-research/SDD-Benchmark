# Contract: Device and Integration API

For devices and integrations. Base path `/ocs/v2.php/apps/service_accounts/api/v1`, header `OCS-APIRequest: true`. JSON with `Accept: application/json`.

## Pair a device

`POST /pair`, no authentication.

```json
{ "accountName": "warehouse-scanners", "code": "402817", "deviceName": "Copier Hall 3" }
```

`deviceName` is 1 to 64 characters without control characters.

`200`:

```json
{ "loginName": "warehouse-scanners", "secret": "ncs_…", "tokenId": 4711,
  "expiresAt": 1781000000, "scopes": ["service_accounts:scan:deliver"] }
```

| Status | Meaning |
|---|---|
| `400` | The request itself is malformed. Decided without looking up the account |
| `403 pairing_refused` | Every other refusal: unknown, ordinary or disabled account, no active code, wrong code, no slots left, feature off. Always the same body |
| `429` | 20 failures from this address within an hour |

A device should not retry a `403` by itself: every wrong try counts, and the fifth ends the code.

## Use the token

HTTP Basic with `loginName` and `secret`, or `Authorization: Bearer <secret>`. It works on WebDAV and APIs within its scope and never on web pages.

## Token self-service

| Method and path | Needs | Purpose |
|---|---|---|
| `GET /self` | Any service token | `accountName`, `displayName`, `token.name`, `token.scopes`, `token.expiresAt` |
| `POST /ocs/v2.php/core/apppassword/rotate` | Any service token | Existing endpoint. Returns a new secret; the old one stops at once. **The expiry does not change** |
| `GET`, `PUT /self/delivery` | Delivery-management permission | Read or set the URL. Managers are notified |
| `POST /self/delivery/test` | Same | Test delivery |
| `GET /self/delivery/log` | Same | Log |

`DELETE /core/apppassword` answers `403` for service tokens.

## Scan to me

Needs the scope `service_accounts:scan:deliver` or full access, and Scan to me turned on for the account. All rules are checked on every request.

| Method and path | Purpose |
|---|---|
| `POST /visits` | Identify a person: `{ "type": "username" or "badge", "value": "…" }` |
| `POST /visits/{visitId}/scans` | Upload: multipart field `file` |
| `GET /visits/{visitId}/scans` | Up to 5 most recent scans of this visit |
| `GET /visits/{visitId}/scans/{scanId}/preview?size=256` | Thumbnail, 64 to 1024 pixels |
| `GET /visits/{visitId}/scans/{scanId}/content` | Download for printing |
| `DELETE /visits/{visitId}` | End the visit |

`POST /visits` returns `{ "visitId": "…", "displayName": "Dr. Aydin" }` and ends the token's previous visit. The device must show the name for confirmation before scanning.

Uploading returns `201` with `{ "id": 12, "name": "Scan 2026-12-25 (2).pdf", "size": 48213, "deliveredAt": 1766650000 }`. The name can differ from the uploaded one. The folder is never returned.

| Status | Meaning |
|---|---|
| `403 person_refused` | Unknown, disabled, opted out, not permitted, or a service account. Always the same body |
| `403 scan_disabled` | Scan to me is off for this account or instance |
| `404` | Visit ended or timed out, or scan unknown, moved or deleted |
| `400 invalid_name` | File name cannot be made safe |
| `507 quota_exceeded` | The person is out of storage; nothing was stored |
| `429` | 10 refused lookups within 10 minutes |

A visit ends after 5 minutes without a request. The device must end it when the person leaves.
