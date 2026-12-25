# Contract: Archive Format and Storage Layout

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R3 – R5, R10, R11)

This is the contract between Outline and the customer's bucket, and between the backup writer and the restore reader. It is customer-visible: people download these files and may import them elsewhere.

## Object layout in the bucket

```text
{bucket}/
└── {destination.prefix}/                     optional, zero or more segments
    ├── .outline-check-{uuid}                 written and deleted by Check connection
    └── {schedule.folder}/                    exactly one segment per schedule
        ├── 2026-12-24T02-00-00Z.zip
        ├── 2026-12-25T02-00-00Z.zip
        └── …
```

- Archive name: `YYYY-MM-DDTHH-mm-ssZ.zip`, the UTC start time of the run. Pattern: `^\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z\.zip$`.
- If the name is already taken (two runs in one second), the run waits one second and uses the next name. It never overwrites.
- Outline reads and deletes only keys of the form `{prefix}/{folder}/{archive name}`. Retention never touches any other key (FR-028).
- Objects are written with content type `application/zip` and no ACL. Bucket policy, encryption and lifecycle are the customer's.

## Zip contents

```text
archive.zip
├── metadata.json                     existing JSON export metadata
├── {Collection name}.json            one per collection; existing CollectionJSONExport shape
├── {Collection name} (1).json        de-duplicated names, as today
├── uploads/…                         attachment bytes at their attachment key, when included
└── .outline-backup/
    ├── manifest.json
    └── manifest.sig
```

### Compatibility (FR-033)

- Collection files and attachment entries are exactly what Settings → Export → JSON writes today.
- `metadata.json` has `exportVersion: 2` for backup archives. Version 2 is version 1 plus the `.outline-backup/` directory. `createdById` and `createdByEmail` are `null` for scheduled runs.
- The existing JSON import ignores directories at the top level, so a backup archive imports there unchanged.
- A version 1 export (no `.outline-backup/`) is accepted by restore and classified `external`.
- Document entries carry `createdByEmail: null` in backup archives.

### manifest.json

UTF-8 JSON. The signature covers the exact bytes of this entry, so readers must hash the bytes as stored and must not re-serialize.

```json
{
  "formatVersion": 1,
  "exportVersion": 2,
  "appVersion": "1.13.0",
  "teamId": "…uuid…",
  "scheduleId": "…uuid…",
  "runId": "…uuid…",
  "scope": "collections",
  "createdAt": "2026-12-24T02:00:00.000Z",
  "includeAttachments": true,
  "collections": [
    { "id": "…uuid…", "name": "Engineering", "path": "Engineering.json", "documentCount": 128 }
  ],
  "files": [
    { "path": "metadata.json", "size": 142, "sha256": "…64 hex…" },
    { "path": "Engineering.json", "size": 913204, "sha256": "…" },
    { "path": "uploads/…/diagram.png", "size": 48211, "sha256": "…" }
  ]
}
```

- `files` lists every entry in the zip except the two under `.outline-backup/`, sorted by `path`.
- Paths use `/`, have no leading `/`, and contain no `.` or `..` segments.

### manifest.sig

```json
{
  "algorithm": "HMAC-SHA256",
  "keyId": "…16 hex…",
  "signature": "…64 hex…"
}
```

- Key: `HKDF-SHA256(SECRET_KEY, salt = teamId, info = "outline.backup.manifest.v1")`, 32 bytes.
- `keyId`: first 8 bytes, hex, of `SHA-256(HKDF-SHA256(SECRET_KEY, salt = teamId, info = "outline.backup.keyid.v1"))`. It identifies the key without revealing it.
- `signature`: HMAC-SHA256 of the bytes of `manifest.json`, hex.
- The key and anything that could derive it never appear in the archive, API, logs or UI (FR-034).

## What Outline records for each archive it writes (FR-035)

On the `backup_runs` row: `destinationId`, `archiveKey`, `archiveSize`, `archiveChecksum` (SHA-256 of the whole zip, computed while uploading), `collectionIds`, `scope`.

## Reader rules

A reader processes an archive in this order and writes nothing to the workspace until step 5 has passed.

1. **Bound the input.** Stop reading when the archive exceeds the maximum archive size, when the entry count exceeds `ImportValidation.maxZipEntries`, or when JSON read into memory exceeds the workspace import limit. Limits apply while consuming, not after buffering.
2. **Reject malformed zips**: duplicate entry names, entry names with `..`, absolute paths or backslashes, symlink entries.
3. **Find the manifest.** If both manifest entries exist, parse them with a 5 MB limit each.
4. **Classify** (see research R5):
   - `verified`: `keyId` matches this workspace's key; signature matches; every file in `files` exists with the same size and SHA-256; the zip has no other entry; and where a run record exists for this destination and key, the whole-archive SHA-256 and size match it; and `teamId` in the manifest is this workspace.
   - `tampered`: `keyId` matches but any check above fails; or the archive is *known* and is not `verified`. An archive is known when a run record matches its destination and key, or its key is inside the folder of an existing schedule on that destination.
   - `external`: everything else.
5. **Decide.**
   - `tampered`: stop with "This archive was changed after it was created" (FR-036).
   - `external`: continue only with explicit confirmation, and for destination archives only for admins. Attribute every page to the person restoring; apply no author, membership or permission data (FR-037, FR-046).
   - `verified`: continue. `createdById` may be honored when that user is still a member of the workspace; otherwise the person restoring is used.
6. **Never apply** from any archive: collection permission, memberships, sharing settings, ownership.

## Writer rules

1. Stream entries into the zip and the zip into a multipart upload; compute each entry's SHA-256 and the whole-archive SHA-256 in the same pass.
2. Add `manifest.json` then `manifest.sig` as the final two entries.
3. Count bytes. On exceeding the maximum archive size, or on any error, abort the multipart upload so no object exists at the archive key (FR-031).
4. Only after the upload completes: record the run as complete, set `lastBackedUpAt` on the collections, then apply retention.
5. Retention failure does not fail the run; it is logged and retried after the next successful run.

## Test vectors

Fixtures in the existing `server/test/fixtures/` directory, named `backup-*.zip` (no new test directory is created), cover: a valid archive; a changed collection file; an added file; a removed file; a removed manifest; a manifest signed for another workspace; a duplicated entry name; a version 1 JSON export; an archive over the entry limit.
