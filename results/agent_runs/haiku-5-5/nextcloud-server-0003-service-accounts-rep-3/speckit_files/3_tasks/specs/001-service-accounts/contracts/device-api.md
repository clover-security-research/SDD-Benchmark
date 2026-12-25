# Contract: Device API

**Audience**: Copiers, scanners, handhelds and integrations (scanner hubs, backup servers).

**Base path**: `/ocs/v2.php/apps/service_accounts/api/v1/device`

## Pairing (no session, no password)

`POST /pair` is public. It does not require an existing session, a password or a token (FR-015).

Request:

```json
{
  "account": "warehouse-scanners",
  "code": "482915",
  "deviceName": "Dock scanner 3"
}
```

Success `201`:

```json
{
  "token": "<device token, shown to the device once>",
  "tokenId": 57,
  "name": "Dock scanner 3",
  "scope": null,
  "expires": 1813552000
}
```

The token has the account's default scope and maximum lifetime, and is named after the device
name (FR-015, US4 scenario 2). It appears in the account's list with the device name (FR-009).

Refusal `401` with the same body for every refusal, so responses do not reveal which accounts
exist (FR-020, spec edge case):

```json
{ "error": "pairing_refused", "message": "The code or account name is not valid." }
```

Refused when: the code is wrong; the account is unknown, disabled, deleted or not a service
account; the code is `used_up`, `fully_used`, `expired` or `replaced`; or the device limit was
already reached in a concurrent request.

Rules:

- Pairing is not blocked by IP-based brute-force protection (FR-018). The endpoint does not call `IThrottler`. Protection is the per-code limit: 5 wrong attempts uses up the code and notifies each manager (FR-016).
- Each device pairing increments `devices_paired` atomically. No more than `deviceLimit` devices pair with one code (FR-019, SC-005).
- A pairing attempt is recorded in the admin audit log (`pairing succeeded or failed`, FR-045).

## Scan to me

All endpoints need the device token, sent as HTTP Basic credentials (`<account>` as username,
`<token>` as password), the same as app passwords. The token must belong to the service account
in the URL path or the request is refused.

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/scan` | Deliver a file for one person (FR-030) |
| GET | `/scan/recent?person={username or badge}` | Five most recent scans with thumbnails (FR-030, US6 scenario 7) |
| GET | `/scan/{fileId}` | Download one of the listed scans for print again (FR-030, US6 scenario 8) |

### Deliver a scan

`POST /scan` as `multipart/form-data` or raw body with headers:

- `X-Service-Person`: username or badge number (FR-033).
- `X-Service-File-Name`: file name, for example `scan-2027-01-14.pdf`.
- `Content-Type`: file type.

Rules, in order:

1. Scan to me on and account active (FR-037). Otherwise refused.
2. Person resolved by username, else by badge number. No match refuses the upload with a message the device can show (US6 scenario 5).
3. Person allowed by the recipient policy: everyone, or member of an allowed group (FR-029, FR-037, US6 scenario 6).
4. Scans folder accessible and creatable for the person. Default `/Scans` is created on first delivery (FR-031). Otherwise refused with an error; nothing is written elsewhere (spec edge case).
5. File written as a hidden `.part` file, then renamed to a non-existing name in the folder. Existing files are not overwritten (FR-032). An interrupted upload leaves no visible file (FR-036).
6. Activity entry for the person and for the service account (FR-035).

Success `201`:

```json
{
  "fileId": 9123,
  "name": "scan-2027-01-14 (2).pdf",
  "folder": "/Scans",
  "size": 482301
}
```

Refusal `403` for policy or account state, `404` for an unknown person, `409` if the folder is not
accessible, and `400` for an invalid file name. Each refusal body has `message` for the device
display.

### List recent scans

`GET /scan/recent?person=...` returns up to five files, newest first (FR-030):

```json
{
  "items": [
    {
      "fileId": 9123,
      "name": "scan-2027-01-14.pdf",
      "size": 482301,
      "modified": 1798100000,
      "thumbnail": "data:image/png;base64,..."
    }
  ]
}
```

Only files in the person's Scans folder that the token may list are returned. `.part` files are
excluded.

### Download for print again

`GET /scan/{fileId}` returns the file content. The device does the printing (FR-030, US6
scenario 8). The file must be in the person's Scans folder and the request must be for a
person the device has listed.

## Errors (device)

| Status | Code | When |
|--------|------|------|
| 401 | `unauthorized` | Token missing, expired, revoked, or account disabled |
| 403 | `forbidden` | Scan to me off, or person outside allowed recipients |
| 404 | `person_not_found` | No username or badge match |
| 409 | `folder_unavailable` | Scans folder not accessible to the person |
| 413 | `too_large` | File over the instance upload limit |
