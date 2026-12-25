# Archive Format

## Layout

```text
<collection name>.json      One per collection, existing JSON export format
metadata.json               Existing file; no email, createdById null
uploads/<...>/<file>        Attachment files, at their storage keys, each once
backup/manifest.json        New
backup/manifest.sig         New; always the last entry
```

The export format version stays 1. Page ids, address ids (`urlId`) and attachment ids are kept. `createdByEmail` is null everywhere. Archives remain importable through Settings → Import, which ignores the `backup` folder.

Object key: `<destination prefix>/<folder>/<YYYY-MM-DDTHH-mm-ssZ>.zip`.

## Manifest

```json
{
  "manifestVersion": 1,
  "outlineVersion": "1.16.0",
  "teamId": "…",
  "scheduleId": "…",
  "scheduleName": "Nightly — departments",
  "folder": "nightly-departments",
  "runId": "…",
  "runAt": "2026-12-25T02:00:04Z",
  "scope": "collections",
  "includeAttachments": true,
  "collections": [{ "id": "…", "name": "…", "path": "Litigation.json", "documentCount": 212 }],
  "missingAttachmentIds": [],
  "totalSize": 734003200,
  "files": [{ "path": "Litigation.json", "size": 1048576, "sha256": "…" }]
}
```

- `files` lists every entry except the manifest itself and the signature.
- `totalSize` is the sum of `files[].size`.
- The manifest contains no destination endpoint, bucket, prefix or credential.

## Signature

`backup/manifest.sig` holds the lower-case hex HMAC-SHA256 of the exact bytes of `backup/manifest.json`.

Key: `HKDF-SHA256(ikm = SECRET_KEY bytes, salt = teamId, info = "outline-backup-manifest-v1", length = 32)`.

The FR-036 wording "every other file except the signature" is met because the signature itself covers the manifest.

## Verification order

All steps use one local copy. The manifest read is capped at 64 MiB and the signature at 1 KiB. Nothing is written until every step passes.

1. Reject invalid paths, duplicate names, and entry counts above the limit.
2. Classify by which of the two backup files exist:

| Manifest | Signature | From a schedule folder, current or former | Elsewhere in a destination, or uploaded |
|---|---|---|---|
| Yes | Yes | Verify | If `teamId` is this workspace, verify; otherwise `other_workspace` |
| One only | | Refuse as changed | Refuse as changed |
| No | No | Refuse as changed | `outside` |

A manifest from another workspace found in a schedule folder is refused as changed.

3. Compare the signature in constant time.
4. For archives read from a destination: the final two key segments must equal `folder` and the formatted `runAt`. In a known schedule folder, `scheduleId` must also match that schedule.
5. Hash every entry. The set of paths, sizes and checksums must equal `files` exactly.

Failure of steps 1 or 3 to 5, for an archive that has a manifest or lies in a schedule folder, gives "This archive was changed after it was created". For outside archives, step 1 failures give "This is not a valid Outline export".

## Content validation

Applied to all archives, signed or not:

- Collection files must match a `zod` schema: valid UUIDs, titles within model limits, no repeated page ids, parents that exist or are null, no cycles.
- Page content must load and pass `check()` against the server editor schema.
- Comment marks for comments that no longer exist on the page are removed.
- Attachment entries are used only if a collection file refers to them, and only through ids and paths listed there. Stored file names pass through the existing key sanitiser.
