# Archive Format Contract: Scheduled Backups

**Feature**: `001-scheduled-backups` | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (Decisions 4, 5, 7, 13)

An archive is a standard zip file in the JSON export format (version 2). Scheduled backups add `manifest.json`. Manual exports from Settings → Export → JSON have the same layout without the manifest. Both are accepted by restore (FR-020, FR-024).

## Zip layout

```text
metadata.json                 # run metadata (existing file, exportVersion 2)
manifest.json                 # backup manifest with checksums and signature (scheduled backups only)
<collection-filename>.json    # one per collection in scope (existing structure)
attachments/<attachment-id>   # attachment bytes (existing layout; omitted when includeAttachments is false)
```

Filenames for collection data follow the existing `serializeFilename(collection.name)` rule with the same de-duplication (`Name (1)`), so the layout matches what `ExportJSONTask` already writes.

## `metadata.json`

Existing file, with one change:

```json
{
  "exportVersion": 2,
  "version": "<application version>",
  "createdAt": "<ISO 8601 UTC>",
  "createdById": "<user id or null for scheduled runs>",
  "createdByEmail": "<email or null>"
}
```

- `exportVersion` is `2` for all new exports (research.md Decision 7). Readers accept `1` and `2`.
- For scheduled backups, `createdById` and `createdByEmail` are `null`. Backups do not carry user emails (research.md Decision 3).

## `manifest.json`

```json
{
  "manifestVersion": 1,
  "workspaceId": "<team id>",
  "scheduleId": "<schedule id>",
  "runId": "<backup run id>",
  "runAt": "<ISO 8601 UTC, same as the run start>",
  "files": [
    { "path": "metadata.json", "sha256": "<hex>", "size": 123 },
    { "path": "Engineering.json", "sha256": "<hex>", "size": 456 },
    { "path": "attachments/<id>", "sha256": "<hex>", "size": 789 }
  ],
  "signature": {
    "algorithm": "HMAC-SHA256",
    "keyId": "v1",
    "value": "<hex>"
  }
}
```

### Rules

- `files` lists every entry in the zip except `manifest.json` itself, with its path exactly as stored in the zip, the SHA-256 of its uncompressed bytes, and its uncompressed size.
- `signature.value` is the HMAC-SHA256 of the canonical JSON of the manifest **without** the `signature` field. Canonical JSON means keys sorted recursively, no insignificant whitespace.
- The key is derived from the server `SECRET_KEY` with HKDF-SHA256, empty salt, info `outline:scheduled-backups:manifest:v1`, length 32 bytes. `keyId` is `v1` and changes if the derivation changes.
- The stored signature is the only signature. Rotating `SECRET_KEY` makes old archives fail verification (spec edge case). Archives are never deleted.

## Verification (before any restore write, FR-023)

1. Read `manifest.json`. If absent, the archive is **unverified**; restore continues and the run records `verification: "unverified"` and the UI marks it "Created outside Scheduled Backups" (FR-024).
2. Check `manifestVersion === 1` and `signature.algorithm === "HMAC-SHA256"`. Anything else fails verification.
3. Recompute the HMAC over the canonical manifest and compare with `crypto.timingSafeEqual`. A mismatch fails verification.
4. For every entry in `files`, stream the zip entry through SHA-256 and compare the digest and size. Any mismatch, missing entry, or extra entry that is not in `files` (other than `manifest.json`) fails verification.
5. On failure, stop with the message **"This archive was changed after it was created"**, mark the run `failed` with reason `verification_failed`, and write nothing to Outline (SC-005).
6. On success, mark the run `verification: "verified"`.

Reads follow the repo's zip limits: entry count, aggregate bytes and per-entry bytes via `ZipHelper` (AGENTS.md). An archive that exceeds them is rejected before verification completes.

## Restore reading rules

- Only `<collection-filename>.json` files and `attachments/*` entries are read for content. Any other entry is ignored after verification.
- Collection data uses the existing JSON import schema (`CollectionJSONExport`, `DocumentJSONExport`, `AttachmentJSONExport` in `server/types.ts`). Each page carries its `id` and `urlId` (web address slug); each attachment carries its `id` (FR-020). These identifiers are what in-place restore matches on (research.md Decision 11).
- For "Restore as new collection", the data is passed to the existing JSON import, which assigns new identifiers (FR-026).

## Compatibility

| Archive | Manifest | Verification | Restore |
|---------|----------|--------------|---------|
| Scheduled backup, `exportVersion` 2 | Yes | Verified (FR-023) | Both modes |
| Manual export, `exportVersion` 2 | No | Unverified (FR-024) | Both modes |
| Manual export or archive from before this feature, `exportVersion` 1 | No | Unverified (FR-024) | Both modes |

## Size limit

The total archive size is checked against `SCHEDULED_BACKUPS_MAX_ARCHIVE_SIZE` before upload (FR-039) and before restore (FR-033). The error names the limit in bytes.
