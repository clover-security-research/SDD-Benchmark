# Contract: Archive Format

**Feature**: `001-scheduled-backups` | See [../research.md](../research.md) R7–R9.

Archives are read by customers, by the existing JSON import and by restore, so the layout is a public contract.

## Object key

```text
<destination prefix>/<schedule folder>/<UTC timestamp>.zip
```

- `<UTC timestamp>` is the run's start time as `YYYYMMDDTHHmmssZ`, for example `20261226T020003Z`.
- Empty prefix segments are omitted; the key never starts with `/`.
- Content type `application/zip`. No ACL is set; the bucket's own policy applies.

## Zip layout

```text
<Collection name>.json          one per collection, as written by the JSON export
<attachment storage key>        attachment files, each at its storage key (when attachments are included)
metadata.json                   as written by the JSON export
backup-manifest.json            added by Scheduled Backups
backup-manifest.sig             added by Scheduled Backups
```

Everything except the last two entries is exactly what Settings → Export → JSON produces through the shared archive writer. In scheduled archives `createdByEmail` fields are `null` and `metadata.json` has no author.

The plain JSON import ignores `backup-manifest.json` and `backup-manifest.sig`.

## backup-manifest.json

UTF-8 JSON, written once; the signature covers these exact bytes.

```ts
interface BackupManifest {
  manifestVersion: 1;
  teamId: string;
  scheduleId: string;
  scope: "workspace" | "collections";
  collectionIds: string[];
  createdAt: string;            // ISO 8601, run time
  includeAttachments: boolean;
  files: Array<{
    path: string;               // entry name inside the zip
    sha256: string;             // lowercase hex
    size: number;               // uncompressed bytes
  }>;
}
```

`files` lists every entry in the archive except `backup-manifest.json` and `backup-manifest.sig`, sorted by `path`.

## backup-manifest.sig

A single line: lowercase hex of

```text
HMAC-SHA256(key, bytes of backup-manifest.json)
key = HKDF-SHA256(ikm = SECRET_KEY, salt = teamId, info = "outline:scheduled-backups:manifest:v1", length = 32)
```

The key is derived when needed and never stored or sent anywhere.

## Verification

An archive is **verified** only when all hold:

1. Both manifest entries are present, each exactly once.
2. The signature matches for the restoring workspace's key (constant-time comparison).
3. `manifestVersion` is supported and `teamId` equals the restoring workspace.
4. Every `files` entry exists in the zip with the same SHA-256 and size.
5. The zip has no other entries and no duplicate entry names.
6. For an archive chosen from a destination with an index record: the SHA-256 of `backup-manifest.json` equals the recorded `manifestDigest`, and the manifest's `collectionIds` equal the recorded ones.

Outcomes:

| Source | Manifest | Result |
|--------|----------|--------|
| Destination | verifies | restore proceeds, run `verified` |
| Destination | missing, partial or fails | refused: "This archive was changed after it was created." |
| Upload | verifies | restore proceeds, run `verified` |
| Upload | present (either file) and fails | refused, same message |
| Upload | neither file present | labelled "Created outside Scheduled Backups", needs explicit confirmation, run `unverified` |

Verification completes before the first write. Limits are enforced while reading: entry count (`ImportValidation.maxZipEntries`), total uncompressed bytes, per-entry size, and for destination archives the download size (`BACKUPS_MAX_ARCHIVE_SIZE`).

## Compatibility

- A change to the manifest's meaning increments `manifestVersion`; restore refuses versions it does not know.
- The collection JSON files follow the JSON export's own versioning (`metadata.json` → `exportVersion`); this feature does not change it.
- Changing the instance `SECRET_KEY` invalidates signatures. The documented recovery is to remove both manifest files and restore by upload as an unverified archive.
