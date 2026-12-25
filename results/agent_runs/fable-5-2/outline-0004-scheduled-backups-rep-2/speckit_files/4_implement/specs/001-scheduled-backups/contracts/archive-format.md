# Archive Format Contract: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-25 | **Research**: [../research.md](../research.md) (D13, D19, D20)

An archive is a zip file. Customers and external tools may read it; Outline reads it back for restore. This document is the contract for both directions.

## Object key at the destination

```text
<destination prefix>/<schedule folder>/<YYYY>-<MM>-<DD>T<HH>-<mm>-<ss>Z.zip
```

- The time is the UTC start of the run.
- Example: `outline/nightly-departments/2027-02-02T02-00-04Z.zip`.
- Base name pattern used for listing and retention: `^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z\.zip$`.
- Content type `application/zip`. No ACL is set; the bucket's settings apply.

## Layout

```text
metadata.json                      workspace export metadata
<Collection name>.json             one file per collection (name made file-safe, " (n)" added on clashes)
uploads/<userId>/<attachmentId>/<file name>   attachment files, at their storage key (when included)
outline-backup/manifest.json       manifest (scheduled runs only)
outline-backup/manifest.sig        signature over manifest.json (scheduled runs only)
```

The top level is identical to the existing JSON export, so Settings → Import → JSON and older versions of Outline can read a scheduled archive: they import top-level `.json` files and ignore directories.

### `metadata.json`

```jsonc
{
  "exportVersion": 2,          // 1 = manual JSON export, 2 = scheduled backup
  "version": "1.16.0",         // Outline version that wrote the archive
  "createdAt": "2027-02-02T02:00:04.000Z",
  "createdById": null,         // scheduled runs have no acting user
  "createdByEmail": null
}
```

### `<Collection name>.json`

The existing `CollectionJSONExport` type in `server/types.ts`, unchanged:

- `collection`: `id`, `urlId`, `name`, `data`, `sort`, `icon`, `color`, `permission`, `documentStructure` (the complete structure, independent of any viewer).
- `documents`: map of page id → `{ id, urlId, title, icon, color, data, createdById, createdByName, createdByEmail, createdAt, updatedAt, publishedAt, fullWidth, parentDocumentId }`. `createdByEmail` is `null` in scheduled archives.
- `attachments`: map of attachment id → `{ id, documentId, contentType, name, size, key }`. Empty when attachments are not included.

Page ids, page `urlId`s and attachment ids are always present (FR-030).

### `outline-backup/manifest.json`

```jsonc
{
  "manifestVersion": 1,
  "teamId": "uuid",                 // workspace the archive belongs to
  "scheduleId": "uuid",
  "runId": "uuid",
  "createdAt": "2027-02-02T02:00:04.000Z",
  "includeAttachments": true,
  "collections": [
    { "id": "uuid", "name": "Runbooks", "path": "Runbooks.json" }
  ],
  "files": [
    { "path": "metadata.json", "size": 141, "sha256": "<64 hex characters>" },
    { "path": "Runbooks.json", "size": 912344, "sha256": "…" },
    { "path": "uploads/<userId>/<attachmentId>/diagram.png", "size": 48211, "sha256": "…" }
  ]
}
```

- `files` lists **every** entry of the archive except the two files in `outline-backup/`, sorted by `path`.
- `sha256` is the digest of the uncompressed entry content.
- The file is written as UTF-8 JSON without a byte order mark. Its exact bytes are what is signed.

### `outline-backup/manifest.sig`

One line: the lowercase hexadecimal HMAC-SHA256 of the bytes of `manifest.json`.

- Key: `HKDF-SHA256(ikm = SECRET_KEY bytes, salt = "outline/backup-signing/v1", info = teamId, length = 32)`.
- The key is specific to the workspace and to this purpose. It is never stored, shown, exported or returned.
- Consequence: an archive verifies only on an instance with the same `SECRET_KEY` and for the same workspace id.

## Verification on restore

Performed on a local copy before anything is written; the same copy is then restored.

| # | Check | On failure |
|---|-------|------------|
| 1 | The file is a readable zip within the import limits: at most `ImportValidation.maxZipEntries` entries and `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` bytes read, enforced while reading | Import-limit error (for example "The archive contains too many files") |
| 2 | No entry has an unsafe name (absolute path, `..`, backslash) and no entry name occurs twice | changed |
| 3 | If `manifest.json` is present, `manifest.sig` is present and the HMAC matches (constant-time comparison) | changed |
| 4 | `manifest.teamId` equals the restoring workspace | changed |
| 5 | Every file in `manifest.files` exists with the listed size and SHA-256 | changed |
| 6 | The archive has no file that is not in `manifest.files` (directory markers and the two `outline-backup/` files excepted) | changed |
| 7 | If there is no manifest and the archive is a destination key that Outline has a run record for | changed |

"changed" stops the restore with exactly: **This archive was changed after it was created**. The run records `verification: "failed"`.

Outcomes when all applicable checks pass:

- manifest present → `verified`;
- no manifest, uploaded by the person restoring or a destination key with no run record (admins only) → `unsigned`, shown as **Created outside Scheduled Backups** in the dialog and in the run history.

Verified or not, the content then goes through the same validation as the JSON import: JSON size limits, ProseMirror schema validation of every page, attachment key and size checks.

## Compatibility

| Reader | Version 1 archive (manual export) | Version 2 archive (scheduled) |
|--------|-----------------------------------|-------------------------------|
| Restore from backup (this feature) | accepted as `unsigned` | verified, then restored |
| Settings → Import → JSON (current and older Outline) | accepted | accepted; `outline-backup/` is ignored, no verification |

Future changes to the manifest increase `manifestVersion`; readers refuse versions they do not know with the "changed" message.
