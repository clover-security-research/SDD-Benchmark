# Contract: Scan to me (FR-036–043)

Base: `/ocs/v2.php/apps/service_accounts/api/v1/scan`. The request is authenticated with a token of a service account that has `scan_enabled = true`. Routes are `#[NoAdminRequired]` and `#[AllowServiceToken]`.

- Upload needs `#[TokenScope(FilesTokenScopes::FILES_WRITE)]`, and list and download need `FILES_READ`. A full-scope token passes both.
- **Recipient** is given as the `recipient` parameter: `username` or `badge:<number>`.

The account-side checks are scan disabled, feature disabled, account disabled and scope missing. They fail with **403** `{"message":"Scan to me is not available"}`.

The recipient-side checks are unknown user, ambiguous or unknown badge, recipient disabled, recipient not in the allowed groups, recipient over quota and recipient is a service account. They fail with **404** `{"message":"Recipient not available"}` and give no further detail (FR-042).

## Upload

`POST /scan/{recipient}/files?name=<fileName>` with the raw file as the body (`Content-Type` as scanned, max size = PHP upload limits).

- The name goes through `IFilenameValidator::sanitizeFilename()` and then `basename()`. An empty result becomes `scan-<Y-m-d_H-i-s>.pdf`.
- Destination: the recipient's Scans folder (R-14). On a collision the file gets a ` (2)` suffix (`getNonExistingName`).
- Response 201: `{ "fileId": 123, "name": "Referral_2027-01-20.pdf", "size": 48213, "folderFallback": false }`
- Side effects: a scan record, an Activity entry for the recipient ("<account display name> scanned <file> to your Scans folder"), and a second Activity entry when the folder fallback was used.

## Last scans

`GET /scan/{recipient}/files`

- Response 200: up to 5 entries `[{ "fileId", "name", "size", "mtime", "thumbnailUrl" }]`, filtered exactly as in R-14.

## Thumbnail

`GET /scan/{recipient}/files/{fileId}/thumbnail?x=256&y=256`

- Returns an image or 404. The same check as for the list applies.

## Download (Print again)

`GET /scan/{recipient}/files/{fileId}`

- Returns a `StreamResponse` with the file content when `fileId` is in the filtered set.
- Any other id → **404** (same as unknown) (FR-038, SC-010).

## Person preferences (session user, personal)

| Method & path | Body | Success | Errors |
|---|---|---|---|
| `GET /ocs/v2.php/apps/service_accounts/api/v1/me/preferences` | | `{scansFolder, badgeNumber}` | |
| `PUT /ocs/v2.php/apps/service_accounts/api/v1/me/preferences` | `{scansFolder?, badgeNumber?}` | 200 | 400 `folder_invalid` (root, not own storage, inside incoming share, not writable), `badge_invalid` |

These routes refuse non-interactive users.
