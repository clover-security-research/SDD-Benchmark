# Archive Format Contract

The archive is the JSON export that Outline ships (`exportVersion` 1) plus two files. Today's JSON import treats every top-level `.json` file except `metadata.json` as a collection and would fail on the manifest, so `JSONAPIImportTask` must also skip `manifest.json`. Outline versions without that change cannot import scheduled archives unless the manifest is removed first.

## Path

```text
<destination prefix>/<schedule prefix or slug>/<YYYY-MM-DDTHH-mm-ssZ>.zip
```

The time is the run's start in UTC, to the second. Colons are replaced because some tools reject them. If the name is already recorded, the run uses the next free second, and the manifest and record use the same value.

## Entries

| Entry | Content |
|---|---|
| `<collection name>.json` | One per collection, as in today's export, with `createdByEmail: null` |
| `<attachment key>` | Once per attachment, only when attachments are included |
| `metadata.json` | As today, with `createdByEmail: null` |
| `manifest.json` | Second to last |
| `manifest.sig` | Last |

No directory entries and no duplicate names. A collection named "manifest" or "metadata" is written with a numeric suffix.

## manifest.json

```json
{
  "manifestVersion": 1,
  "archiveId": "…",
  "workspaceId": "…",
  "scheduleId": "…",
  "runAt": "2027-02-01T02:00:03.000Z",
  "files": [
    { "path": "Engineering.json", "size": 48210, "sha256": "<64 hex characters>" }
  ]
}
```

`files` lists every entry except `manifest.json` and `manifest.sig`. The signature protects the manifest itself, which cannot contain its own hash.

## manifest.sig

UTF-8 text: `v1=` followed by the lowercase hex HMAC-SHA256 of the exact bytes of `manifest.json`.

Key: `HKDF-SHA256(ikm = SECRET_KEY bytes, salt = workspaceId, info = "outline:backup-signing:v1", length = 32)`. Compared in constant time.

## Reader requirements

1. Reject invalid, duplicate, directory and unlisted entries, and listed files that are absent. Do not skip them.
2. Check the signature before trusting any manifest field.
3. Compare the workspace, then the archive record, or folder and file name if there is no record.
4. Hash each file while reading, enforcing entry count, per-entry and total expanded limits on actual bytes.
5. An unknown `manifestVersion` is refused with a message to upgrade Outline, not reported as tampering.

## Limits

| Limit | Value |
|---|---|
| Archive size | `BACKUP_MAX_ARCHIVE_SIZE` |
| Expanded size | 10 × the archive limit |
| Entries | 1,000,000 |
| One collection JSON file | 512 MB, and about 8,000,000 values, counted before it is parsed as small files can expand to gigabytes in memory |

Writers and readers use the same constants. For recorded archives the reader uses the larger of the limit and the recorded values, so lowering the cap does not strand older backups.
