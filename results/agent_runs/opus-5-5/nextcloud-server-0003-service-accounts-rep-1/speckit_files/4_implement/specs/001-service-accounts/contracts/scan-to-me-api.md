# Contract: Scan to me (device side)

Base: `/ocs/v2.php/apps/service_accounts/api/v1/scan`. These routes are called by a device authenticated with a **service token** (Basic or Bearer).

Preconditions, checked in this order before any file access. Any failure returns the same generic response as an unknown recipient, unless noted otherwise.
1. The caller is a service account and the feature is enabled. Otherwise `403`.
2. Scan to me is enabled for the calling account. Otherwise `403 scan_to_me_disabled`.
3. The token scope check is done by `TokenScopeMiddleware`: upload needs `files:files:write`; list, preview and download need `files:files:read`. Otherwise `403`.
4. The recipient resolves to exactly one enabled, personal (non-service) account in the receiver groups. Otherwise `404 {"message":"recipient not found"}`.

`{recipient}` is either a username or `badge:<number>`, URL-encoded.

## Upload

`POST /recipients/{recipient}/files?name=<filename>`, body = raw file bytes (`Content-Type` as appropriate). Uploads are capped by the PHP upload limit. Chunked upload is out of scope for this release.

- `201 {"fileId": int, "name": "Referral (2).pdf", "size": int, "mtime": int}`
- The name is sanitised with `IFilenameValidator::sanitizeFilename` on the basename, then made unique with `getNonExistingName`. Nothing is ever overwritten.
- The target folder is the person's `scans_folder` if it is a creatable folder in their own storage, else `/Scans` (created if needed).
- `507 {"message":"Insufficient storage"}` when the person's quota is exhausted.
- Side effects: an `oc_sa_scan_deliveries` row, Activity `scan_received` for the person (author = service account), and file events attributed to the service account.

## Recent list

`GET /recipients/{recipient}/recent`

```json
[{"fileId": 123, "name": "Referral.pdf", "size": 48211, "mtime": 1798000000,
  "previewUrl": "/ocs/v2.php/apps/service_accounts/api/v1/scan/recipients/u/files/123/preview?x=256&y=256"}]
```

The list contains at most 5 entries, newest first. It includes only files that **this** account delivered to this person in the last 15 minutes and that still exist inside the current effective Scans folder.

## Preview and download (Print again)

- `GET /recipients/{recipient}/files/{fileId}/preview?x=&y=` returns `200 image/*`.
- `GET /recipients/{recipient}/files/{fileId}` returns `200` with the file stream (`Content-Disposition: attachment`).
- Any `fileId` without a matching delivery record within the window returns `404`. This covers other files of the person, other people's files, files older than 15 minutes, and moved files.
