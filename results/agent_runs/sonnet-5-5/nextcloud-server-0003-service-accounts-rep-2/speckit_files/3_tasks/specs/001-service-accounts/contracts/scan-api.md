# Contract: Scan to me (device-facing)

Base `/ocs/v2.php/apps/service_accounts/api/v1/scan`. Authentication is a service token of the account (Basic with `loginName:token`, or an equivalent bearer form). Every method requires the `scan_to_me` token scope, which the default scope includes.

Common refusal: any of these returns the same `404` with message `Person not found`, so callers cannot tell the cases apart (FR-031):
- unknown username,
- unknown or ambiguous badge number,
- a person outside the allowed groups,
- a disabled recipient account.

Separate, non-sensitive refusals:
- `403` when Scan to me is off for the account, the scope does not include it, or the account is disabled.
- `401` for an invalid token.

## Person identification

Each request names the person by exactly one of:
- `user`: a username,
- `badge`: a badge number.

## Endpoints

### Upload: `POST /scan/upload`

`multipart/form-data` with `user` or `badge`, and `file` (any type, normally a PDF).

Behaviour:
1. Guard checks run first (feature, scope, account state, person).
2. The Scans folder is resolved. The default `/Scans` is created if missing. A custom folder must exist and be writable.
3. The file name is sanitised. It never leaves the folder, and an empty file is rejected.
4. A collision gets a suffix through the existing non-existing-name helper. Nothing is overwritten.
5. The file is written. A row is added to `sa_scan_deliveries`, the recipient gets an activity entry attributed to the account, and an audit entry is written.

Success `200`:

```json
{ "fileId": 9912, "name": "scan 2026-12-24 (2).pdf", "size": 183021, "mtime": 1766565000 }
```

Errors:
- `400` empty or invalid file, or a name that is empty after sanitising.
- `404` person refusal (above).
- `409` the chosen folder is missing, or is not a folder.
- `403` the chosen folder is not writable (a clear message, nothing is written elsewhere).
- `413` the file exceeds the size limit.
- `507` the recipient is over quota.

### Recent: `GET /scan/recent?user=…|badge=…`

Returns up to 5 files, newest first. Only files delivered through this account to this person are included.

```json
[ { "fileId": 9912, "name": "scan.pdf", "size": 183021, "mtime": 1766565000,
    "thumbnail": "/ocs/v2.php/apps/service_accounts/api/v1/scan/thumbnail/9912?user=jdoe" } ]
```

### Download: `GET /scan/file/{fileId}?user=…|badge=…`

Streams the file. `404` if the id is not a file delivered by this account to this person, with the same body as the person refusal.

### Thumbnail: `GET /scan/thumbnail/{fileId}?user=…|badge=…&x=64&y=64`

Same record check as download. The size is bounded (at most 256).

## Personal settings (not device-facing)

The Scans folder preference is described in [management-api.md](./management-api.md#personal-files-setting-core-app-files).

## Badge number

New profile property `badge_number`:
- Private scope by default.
- Editable by the person and by admins.
- Unique across the instance.
- Saving a value already in use returns the standard profile validation error (`400`).
