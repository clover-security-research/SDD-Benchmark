# Archive Format Contract: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Research**: [../research.md](../research.md) (R4, R5, R12)

Archives are the interface between Outline and the customer's storage, and between Outline versions. Customers may also inspect them with their own tools.

## Object key (FR-024)

```text
<prefix>/<folder>/<YYYYMMDDTHHMMSSZ>.zip
```

- `prefix` is the destination prefix. It is normalized without leading or trailing `/`, and when it is empty the leading segment is dropped.
- `folder` is the schedule folder (R12 rules). It is unique and non-nesting per destination.
- The timestamp is the run's `startedAt` in UTC, for example `20261212T020000Z.zip`. Names sort lexicographically in time order.
- Retention only considers keys that match `^<prefix>/<folder>/\d{8}T\d{6}Z\.zip$`, so they are direct children of the folder.

## Zip layout (FR-023)

```text
metadata.json                         # existing JSONExportMetadata
<Collection name>.json                # one per collection, existing CollectionJSONExport
<Collection name> (1).json            # name collisions, as today
uploads/<userId>/<attachmentId>/<name> # attachment files at their storage key (when Include attachments is on)
.outline-backup/manifest.json         # backup manifest (new)
.outline-backup/manifest.sig          # hex HMAC-SHA256 of manifest.json bytes (new)
```

- `<Collection name>.json` and `metadata.json` use the **unchanged** `CollectionJSONExport` and `JSONExportMetadata` types in `server/types.ts`. These include `collection.id`, `collection.urlId`, and for each document `id`, `urlId` and `parentDocumentId`, plus each attachment's `id` and `key`.
- For scheduled runs, `metadata.json` has `createdById: null` and `createdByEmail: null`, and document `createdByEmail` is `null` (emails are not included, R4).
- Entries are written in this order: collection JSON files, attachments, `metadata.json`, then `.outline-backup/manifest.json` and `.outline-backup/manifest.sig` **last**.
- Because the manifest sits in a subdirectory, the existing JSON import (`JSONAPIImportTask`) ignores it. Backup archives therefore import through Settings → Import → JSON unchanged.

## manifest.json (FR-025)

```json
{
  "format": "outline-backup",
  "version": 1,
  "teamId": "0d8a…",
  "scheduleId": "4f1c…",
  "scheduleName": "Nightly — departments",
  "runId": "a72e…",
  "createdAt": "2026-12-12T02:00:03.512Z",
  "outlineVersion": "1.x.y",
  "includeAttachments": true,
  "collections": [{ "id": "…", "name": "Engineering", "path": "Engineering.json" }],
  "files": [
    { "path": "Engineering.json", "sha256": "e3b0c442…", "size": 18234 },
    { "path": "uploads/…/diagram.png", "sha256": "…", "size": 52311 },
    { "path": "metadata.json", "sha256": "…", "size": 160 }
  ]
}
```

- `files` lists **every** entry in the zip except the two `.outline-backup/*` entries.
- `sha256` is lowercase hex.
- The manifest is UTF-8 JSON without a BOM. The signature covers its exact bytes, so no canonicalization is needed.

## manifest.sig

```text
hex( HMAC-SHA256( key = HKDF-SHA256(ikm = hex-decoded SECRET_KEY, salt = teamId, info = "outline:backup-signing:v1", L = 32), message = bytes(manifest.json) ) )
```

The key is never stored or exposed.

## Verification algorithm (FR-030, FR-031)

1. Open the zip under the import limits: entries ≤ `ImportValidation.maxZipEntries`, total bytes ≤ the `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` chain. Stop reading at a limit and fail with nothing written.
2. If `.outline-backup/manifest.json` is absent, the archive is **external** ("Created outside Scheduled Backups") and can still be restored, subject to permissions (FR-031).
3. If `manifest.teamId` is not the current team, the archive is **external** and in-place restore is refused.
4. Compute the HMAC with the current team's key and compare it to `manifest.sig` with `safeEqual`. If they differ, verification **fails** with "This archive was changed after it was created". Admins may override with `treatAsExternal` (secret rotation).
5. Stream every entry, computing SHA-256 and size. Verification **fails** if any of these hold:
   - a listed file is missing;
   - a listed file's hash or size differs;
   - a top-level `.json` file is not listed;
   - an attachment referenced from a collection JSON `attachments` map is not listed.
6. Verification succeeds: the archive is **verified**.

A failure at any step happens before the first database write.

## Compatibility guarantees

- Version-1 manifests must stay verifiable by later Outline versions. New fields may be added, and unknown fields are ignored. A `version` above the supported version is treated as **external**, not as a failure.
- Archives from Settings → Export → JSON (no manifest) are accepted by restore as external.
