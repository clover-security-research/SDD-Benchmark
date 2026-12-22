# Contract: Backup Archive Format (JSON export version 2 plus signed manifest)

This is the external format written into customer buckets and read back by restore. JSON importers and third-party tools depend on it.

## Location

Archives are stored at this key (FR-027):

```text
<destination.prefix>/<schedule.prefix || schedule.slug>/<YYYYMMDD>T<HHmmss>Z.zip
```

- Empty segments are dropped, and the key never starts with `/`.
- Archive pattern (used for retention and listing): basename matches `^\d{8}T\d{6}Z\.zip$`.
- Connection checks write `<destination.prefix>/outline-check.txt`, which never matches the archive pattern.

## Zip layout

| Entry | Content |
|---|---|
| `metadata.json` | `{ "exportVersion": 2, "version": "<outline version>", "createdAt": ISO, "createdById": null, "createdByEmail": null }` |
| `<Collection name>[ (n)].json` | Existing `CollectionJSONExport` shape (`server/types.ts`). Each document has `id`, `urlId`, `title`, `icon`, `color`, `data` (ProseMirror JSON), `createdAt`, `updatedAt`, `publishedAt`, `fullWidth`, `parentDocumentId`, `createdById`, `createdByName`, `createdByEmail` (null unless allowed), and `attachments[id] = { id, documentId, contentType, name, size, key }`. The structure uses the full `documentStructure` (every published page, regardless of a user's view). |
| `<attachment.key>` | Raw bytes. Present only when `includeAttachments` is set. |
| `outline-backup/manifest.json` | `BackupManifest`, canonical JSON (sorted object keys, no insignificant whitespace, UTF-8) |
| `outline-backup/manifest.sig` | Lower-case hex `HMAC-SHA256(K_team, bytes(manifest.json))` |

**Version 1 compatibility**: version 2 differs from version 1 only by guaranteeing ids and urlIds and by adding the `outline-backup/` directory. The JSON importer accepts `exportVersion` 1 and 2. Settings → Export → JSON keeps writing version 1 with no manifest.

## Signing key

```text
K_team = HKDF-SHA256(ikm = hex-decode(SECRET_KEY), salt = "outline-backup-signing-v1", info = teamId, length = 32)
```

If `SECRET_KEY` is rotated, archives signed with the old key no longer verify. Restoring them then fails as "changed". This is documented as an operator note in the configuration contract.

## Manifest

```json
{
  "collectionIds": ["uuid"],
  "createdAt": "2026-12-12T02:00:03.120Z",
  "exportVersion": 2,
  "files": [{ "path": "metadata.json", "sha256": "hex", "size": 123 }],
  "formatVersion": 1,
  "runId": "uuid",
  "scheduleId": "uuid",
  "workspaceId": "uuid"
}
```

## Verification algorithm (restore, before any write)

1. **Read safely**. Enforce `maxEntries`, the per-entry size limit and the total uncompressed size limit while reading. Reject any entry with an absolute path, a `..` segment, a backslash, a drive letter or a NUL byte (FR-038). If either rule is broken, reject the whole archive.
2. **Classify**:
   - Neither manifest entry is present: **unsigned**.
   - Exactly one of the two is present: **failed**.
   - Both are present: continue to step 3.
3. **Check the manifest and signature**. Parse `manifest.json`; invalid JSON means **failed**. Then check the signature with a constant-time comparison (`safeEqual`); a mismatch means **failed**.
4. **Check the workspace**. If `manifest.workspaceId` differs from the restoring team id, the result is **failed** (US4.3).
5. **Check the entries**:
   - The set of entries other than `outline-backup/manifest.{json,sig}` must equal the set of `files[].path` exactly. Duplicate paths, extra entries and missing entries all mean **failed**.
   - Each entry's streamed SHA-256 and byte count must match. A mismatch means **failed**.
6. If every check passes, the archive is **verified**.

If the result is **failed**, the restore stops with the user-facing message "This archive was changed after it was created" and writes nothing (FR-036, SC-006).
