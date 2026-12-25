# Contract: Archive Format

Archives are zip files in the existing JSON export format, plus a signed manifest. They are read by restores, by the existing JSON import and by customers' own tools.

## Location

```text
<destination prefix>/<schedule folder>/<YYYY-MM-DDTHH-mm-ssZ>.zip
```

The time is the run time in UTC, for example `outline/legal-nightly/2027-01-14T02-00-07Z.zip`. An empty destination prefix is left out, without a leading slash.

## Contents

| Path | Contents |
| ---- | -------- |
| `<collection name>.json` | `CollectionJSONExport` from `server/types.ts`. One per collection. Names are made unique; `metadata` and `manifest` are reserved |
| `uploads/<…>/<file>` | Attachments, at their storage key. Each once, even if several pages use it |
| `metadata.json` | `JSONExportMetadata`, current `exportVersion`, `createdByEmail: null` |
| `manifest.json` | See below |
| `manifest.sig` | Signature. The last entry |

Differences from an export made in Settings → Export:

- `createdByEmail` is `null` on every document.
- The collection object holds only `id`, `urlId`, `name`, `data`, `icon`, `color`, `sort` and `documentStructure`.
- An attachment missing from Outline's storage has no file. It stays listed in the collection's `attachments` and in `missingAttachments` in the manifest.
- With **Include attachments** off, there are no attachment files and `includesAttachments` is `false`.

## `manifest.json`

```json
{
  "version": 1,
  "workspaceId": "…",
  "schedule": { "id": "…", "name": "Legal nightly", "folder": "legal-nightly" },
  "runId": "…",
  "runAt": "2027-01-14T02:00:07Z",
  "appVersion": "1.16.0",
  "includesAttachments": true,
  "collections": [
    { "id": "…", "name": "Litigation", "path": "Litigation.json", "documentCount": 412 }
  ],
  "missingAttachments": ["…"],
  "files": [
    { "path": "Litigation.json", "size": 1048576, "sha256": "<64 lowercase hex characters>" }
  ]
}
```

- `files` lists every entry except `manifest.json` and `manifest.sig`. `size` is the uncompressed size.
- `runAt` has no fractional seconds and equals the time in the file name.

## `manifest.sig`

64 lowercase hex characters, without a line break:

```text
key       = HKDF-SHA256(ikm = SECRET_KEY bytes, salt = empty, info = "outline-backup-manifest:v1:" + workspaceId, length = 32)
signature = HMAC-SHA256(key, exact bytes of manifest.json)
```

## Verification

In this order. Nothing is written to the workspace until all steps pass.

1. The zip opens, is within the limits, and has no unsafe path, duplicate path or directory entry.
2. Manifest and signature are both present. If only one is present: refuse. If neither: refuse from a destination; treat as unverified from an upload.
3. The signature matches, using a constant-time comparison.
4. `workspaceId` is this workspace and `version` is supported.
5. From a destination: the key ends with `/<schedule.folder>/<runAt>.zip`, or equals it when there is no prefix.
6. The entries are exactly the listed files plus the manifest and signature.
7. Every file matches its size and SHA-256.
8. `metadata.json` has a supported `exportVersion`, and the chosen collection's JSON passes the schema and parses as editor content.

Unless listed here, a failure in steps 1–7 shows **"This archive was changed after it was created"**:

| Cause | Message |
| ----- | ------- |
| Not a zip, or a limit exceeded | Says so, and names the limit |
| Signature does not match | "This archive was changed after it was created", followed by a note that this also appears for archives from another workspace or Outline instance, or from before the server's secret key changed. These causes cannot be told apart |
| Neither manifest nor signature, from a destination | "This archive was not created by Scheduled Backups. To restore it, upload it." |
| Unsupported `version` or `exportVersion` | "This archive was made by a newer version of Outline" |

Unverified uploads follow steps 1, 2 and 8.

## Pages that are not valid

The content of an unverified archive can be anything, and limits can change after an archive was signed. A page is skipped with the reason `invalid`, and the rest is restored, if its content does not match the editor schema, its title is longer than Outline allows, or its text or collaborative state is too long.

## Limits

Used by both writer and reader, in `shared/validations.ts` except where noted. A run that would exceed one fails.

| Limit | Value |
| ----- | ----- |
| Archive size | `BACKUP_MAX_ARCHIVE_SIZE` |
| Total uncompressed size | 4 × `BACKUP_MAX_ARCHIVE_SIZE` |
| Entries | 500,000 |
| One collection's JSON | 400 MB, below the longest string Node.js can hold |
| `manifest.json` | 200 MB |
| `metadata.json` | 1 MB |
| Name of one entry | 2 KB, and 128 MB for all names |
| Unsigned archive, one collection's JSON | 64 MB |
| Unsigned archive, total uncompressed size | The workspace import limit + 256 MB |
| One attachment | Total limit while verifying. Its size must equal the signed one |

If an operator lowers the cap, archives above the new cap cannot be restored until it is raised.

## Compatibility

- The existing JSON import must accept these archives. It ignores `manifest.sig` already, and must be changed to ignore a `manifest.json` without a `collection` property.
- Changing the manifest's meaning requires a new `version`. Readers keep accepting older versions.
