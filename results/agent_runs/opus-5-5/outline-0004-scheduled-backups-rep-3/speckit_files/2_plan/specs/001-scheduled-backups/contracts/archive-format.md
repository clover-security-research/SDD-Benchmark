# Archive Format Contract: Scheduled Backups (JSON export version 2)

**Feature**: `001-scheduled-backups` | **Date**: 2026-12-12 | **Research**: [../research.md](../research.md) (R7, R9)

Archives are consumed by people (auditors, admins inspecting a bucket), by Outline's restore, and potentially by external tools. This contract fixes their location, layout, manifest and signature.

## Location and naming

```text
<destination prefix>/<schedule folder>/<YYYY-MM-DD>T<HHmmss>Z.zip
e.g. outline/nightly-departments/2026-12-12T020004Z.zip
```

- Timestamp is the run start in UTC.
- Retention considers only objects **directly** in `<prefix>/<folder>/` whose name matches `^\d{4}-\d{2}-\d{2}T\d{6}Z\.zip$`.
- Upload uses multipart; aborted uploads leave no object.

## Zip layout

```text
metadata.json
<Collection name>.json                 # one per collection; duplicate names get " (1)", " (2)"…
<attachment key path>                  # e.g. uploads/<uuid>/<uuid>/image.png, only if includeAttachments
outline-backup/manifest.json
outline-backup/manifest.sig
```

### metadata.json

Same shape as `JSONExportMetadata` (version 1) with:

```json
{
  "exportVersion": 2,
  "version": "1.x.y",
  "createdAt": "2026-12-12T02:00:04.000Z",
  "createdById": null,
  "createdByEmail": null
}
```

`createdById` is the actor for Run now and `null` for scheduled runs.

### `<Collection>.json`

Identical to version 1 (`CollectionJSONExport`: `collection` with `id`, `urlId`, `name`, `data`, `icon`, `color`, `permission`, `sort`, `documentStructure`…, `documents` keyed by id, `attachments` keyed by id with `key`), with two additional per-document fields:

| Field | Type | Meaning |
|---|---|---|
| `collectionId` | uuid | Collection the page belonged to at backup time |
| `index` | number | Position among siblings in `documentStructure` |

`createdByEmail` is always `null` in backups. Readers MUST ignore unknown fields.

### outline-backup/manifest.json

UTF-8 JSON, serialized without insignificant whitespace, keys in the order below; `files` sorted by `path` (byte order).

```json
{
  "manifestVersion": 1,
  "workspaceId": "uuid",
  "scheduleId": "uuid",
  "runId": "uuid",
  "createdAt": "2026-12-12T02:00:04.000Z",
  "files": [
    { "path": "Finance.json", "size": 18234, "sha256": "hex…" },
    { "path": "metadata.json", "size": 120, "sha256": "hex…" },
    { "path": "uploads/…/image.png", "size": 52011, "sha256": "hex…" }
  ]
}
```

- Every zip entry except `outline-backup/manifest.json` and `outline-backup/manifest.sig` is listed.
- `sha256` is of the **uncompressed** entry bytes.

### outline-backup/manifest.sig

ASCII hex of `HMAC-SHA256(K, bytes of manifest.json)` where

```text
K = HKDF-SHA256(ikm = SECRET_KEY (hex-decoded), salt = "outline-backup-manifest-v1", info = workspaceId, length = 32)
```

The key is never written to the archive and cannot be derived from it (FR-026).

## Verification algorithm (restore, FR-029 / FR-030)

1. Open the zip with `ZipHelper` limits (entry count, aggregate bytes, per-entry size).
2. If `outline-backup/manifest.json` is absent → `verified = "none"`, label "Created outside Scheduled Backups"; continue (all entries are considered).
3. Otherwise read manifest and signature; compute `K` for the **current** workspace; compare with `timingSafeEqual`.
   - Mismatch (tampered, different workspace, or rotated `SECRET_KEY`) → fail "This archive was changed after it was created" unless an admin passed `allowUnverified`, in which case `verified = "unverified"` and the override is audited.
4. Check `manifest.workspaceId` equals the current workspace (redundant with the signature; fails the same way).
5. Stream each listed entry, recompute SHA-256 and size; any mismatch or missing listed entry → fail "This archive was changed after it was created" (never overridable).
6. Entries not listed in the manifest are ignored by all later steps.
7. Only after steps 1–6 and authorization succeed may any write happen.

## Compatibility

- Restore accepts `exportVersion` 1 (Settings → Export → JSON) and 2.
- The existing JSON import (`JSONAPIImportTask`) accepts version 2 and ignores `outline-backup/` and the extra document fields, so "Restore as new collection" behaves exactly like today's JSON import.
- Settings → Export → JSON continues to produce version 1.
