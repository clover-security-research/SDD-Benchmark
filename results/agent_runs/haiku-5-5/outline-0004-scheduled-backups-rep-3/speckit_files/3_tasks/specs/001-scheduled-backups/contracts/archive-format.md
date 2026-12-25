# Contract: Archive Format

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md) (R3, R4) | **Date**: 2026-12-24

An archive is a zip file in the existing workspace JSON export layout (FR-018), with a manifest and signature added for archives written by scheduled runs (FR-020).

## Layout

```text
metadata.json                 existing export metadata, exportVersion 2 for scheduled archives
<collection name>.json        one per collection, existing shape (CollectionJSONExport)
<attachment key>              attachment file bytes, at the attachment's storage key (existing)
backup-manifest.json          manifest (new, scheduled archives only)
backup-manifest.sig           signature over backup-manifest.json (new, scheduled archives only)
```

- Collection file names follow `ExportJSONTask`: `serializeFilename(collection.name)`, with a numeric suffix on collisions.
- Attachment paths use the attachment's storage key, as `ExportJSONTask` does through `AttachmentHelper.addToArchive`. Attachments are present only when "Include attachments" was on for the run.
- Page and attachment identifiers are preserved in the JSON, as in the existing export (FR-018). The page `id`, `urlId` and `documentStructure` entries are what in-place restore matches on.

## `metadata.json`

Existing fields, plus scheduled-archive fields.

```json
{
  "exportVersion": 2,
  "version": "application version string",
  "createdAt": "ISO 8601 timestamp",
  "createdById": "uuid or null for scheduled runs",
  "createdByEmail": null,
  "backup": {
    "teamId": "uuid",
    "scheduleId": "uuid",
    "scheduleName": "string",
    "runId": "uuid",
    "scheduledFor": "ISO 8601 timestamp"
  }
}
```

- `exportVersion`: `1` for archives from the existing JSON export, which have no `backup` object and no manifest. `2` for archives from this feature. Restore accepts both (spec Assumptions: archive layout version).
- `createdById` and `createdByEmail` are `null` for scheduled runs, because no user starts them (FR-041).

## `backup-manifest.json`

```json
{
  "manifestVersion": 1,
  "workspaceId": "uuid",
  "scheduleId": "uuid",
  "runId": "uuid",
  "createdAt": "ISO 8601 timestamp",
  "files": [
    { "path": "metadata.json", "size": 0, "sha256": "hex" },
    { "path": "Engineering.json", "size": 0, "sha256": "hex" },
    { "path": "uploads/…/diagram.png", "size": 0, "sha256": "hex" }
  ]
}
```

- `files` lists every other file in the archive, including `metadata.json`. It does not list `backup-manifest.json` or `backup-manifest.sig`.
- `sha256` is the lowercase hex SHA-256 of the file's uncompressed bytes.
- Paths are the exact zip entry names. Entries whose names are absolute, contain `..`, or are duplicated are refused.

## `backup-manifest.sig`

- Content: base64 of `HMAC-SHA256(key, bytes of backup-manifest.json)`, exactly as stored in the zip. No trailing whitespace is part of the signed value.
- `key = HKDF-SHA256(ikm = SECRET_KEY bytes, salt = empty, info = "scheduled-backups:manifest:" + workspaceId, length = 32)`, where `workspaceId` is the value in the manifest being verified.
- Verification uses the bytes of `backup-manifest.json` as read from the archive, never a re-serialized copy.

**Binding**: Because the key depends on `workspaceId`, changing the manifest's workspace identifier invalidates the signature. An archive written by another workspace on the same server verifies with that workspace's key, so restore as a new collection can use it (spec Assumptions).

**Rotation**: Rotating `SECRET_KEY` makes existing signatures unverifiable. Checksums remain checkable without the key (spec Assumptions). The operator guide states this.

## Verification algorithm (restore, before any write)

1. Open the zip with `ZipHelper.walk`, with `maxEntries` and `maxTotalSize` set (FR-031). Limits are enforced while reading.
2. Read `backup-manifest.json` and `backup-manifest.sig`.
   - If the manifest is absent, the archive is `plain_export` (exportVersion 1, or any archive without a manifest). Continue without signature checks, labelled "Created outside Scheduled Backups" (FR-028). Its run is recorded with `verified = false`.
   - If the manifest is present but the signature is absent or does not verify, refuse with "This archive was changed after it was created" (FR-027, User Story 5 scenario 4).
3. For every zip entry other than the two manifest files:
   - it must appear in `files`, otherwise refuse (spec edge case: a file missing from the manifest is unverifiable);
   - its size and SHA-256 must match, otherwise refuse with the same message.
4. Every path in `files` must exist in the zip, otherwise refuse with the same message.
5. Only after steps 1 to 4 pass may content be written.

Hashing streams each entry and never buffers the whole entry. A failed check writes nothing and records a `failed` restore run with `verified = false`.

## Restore semantics by mode

| Mode | Identifier handling | Written content |
|------|--------------------|-----------------|
| `new_collection` | Creates new identifiers, as the JSON import does (`JSONAPIImportTask`) | New collection, documents and attachments |
| `in_place` | Matches pages by archived `id` (FR-024). Refuses if any archived page id belongs to another workspace (FR-025) | Updates to existing pages (new revision), restore of trashed pages, recreation of permanently deleted pages with original `id` and `urlId`, moves of pages back to the target collection, attachment reuse or upload (FR-026) |

For `in_place`, the page's archived position in `documentStructure` is applied to the target collection. Pages created after the archive are not in the archive and are left alone.

## Compatibility

- Archives from the existing workspace JSON export (exportVersion 1, no manifest) restore with the "Created outside Scheduled Backups" label and `verified = false`.
- Archives from this feature (exportVersion 2, with manifest) are verified before use.
- Unknown `exportVersion` values are refused with a message naming the version, so future layouts are not misread.
- Adding fields to the metadata or collection JSON is compatible. Removing or renaming a field is a breaking change and requires a new `exportVersion`.

## Limits

| Limit | Source | Value |
|-------|--------|-------|
| Maximum archive size written | `BACKUP_MAX_ARCHIVE_SIZE` | 20 GB default (FR-040) |
| Maximum total uncompressed size read | `FILE_STORAGE_WORKSPACE_IMPORT_MAX_SIZE` | existing setting |
| Maximum entry count | `BACKUP_RESTORE_MAX_ENTRIES` | 100,000 default |
| Maximum single entry size | existing per-entry import limit | existing setting |

Limits are checked while reading and before any content is written. A zip whose individually valid entries together exceed a total limit is rejected before any content is written (spec edge case).
