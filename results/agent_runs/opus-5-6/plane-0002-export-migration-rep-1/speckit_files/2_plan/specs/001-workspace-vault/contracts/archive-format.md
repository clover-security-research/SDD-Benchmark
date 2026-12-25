# Contract: `.plane` archive, version 1

All integers are big-endian. Writers and readers live in `plane/vault/container.py`; the manifest and records in `plane/vault/archive/`.

## Container

| Section | Content |
|---|---|
| Magic | 8 bytes, `PLANEVLT` |
| Core length, core | `u32`, then JSON: `container_version` (1), `archive_id`, `suite` (`AES-256-GCM`), `segment_size` (1 MiB), `created_at` |
| Slots length, slots | `u32`, then a JSON array of wrapped keys (at most 8) |
| Body | Encrypted segments |
| Trailer | 32-byte SHA-256 of the body, then the 32-byte origin MAC |

Core and slots are each limited to 64 KiB, checked before reading. The core holds no workspace name, slug or personal data.

### Segments

- Each segment holds up to 1 MiB of plaintext plus a 16-byte tag.
- Nonce: 11-byte segment counter, then 1 byte that is `1` for the last segment and `0` otherwise.
- Associated data: SHA-256 of magic, core length and core.
- The data key is random and used for one archive only.

A body that ends without a final segment, or has data after it, is rejected.

### Slots

| `type` | Fields | Wrapping key |
|---|---|---|
| `workspace` | `key_id`, `nonce`, `wrapped` | HKDF of the workspace key, `info="vault/wrap"`, salt = `archive_id` |
| `transfer` | `nonce`, `wrapped` | HKDF of the transfer base key, `info="vault/transfer-wrap"`, salt = `archive_id` |

The transfer base key is `HKDF(secret, info="vault/transfer")`. Transfer secrets look like `plane-ts-` followed by 52 base32 characters. Slot tampering only makes unwrapping fail.

### Origin MAC

`HMAC-SHA256(HKDF(workspace key, info="vault/origin", salt=archive_id), magic ‖ core length ‖ core ‖ body length ‖ body SHA-256)`

Always written. It is checked whenever the instance holds the key named by the `workspace` slot.

| Opened with | Origin MAC | Result |
|---|---|---|
| Workspace slot | valid | Source proven |
| Workspace slot | invalid | **Rejected** |
| Transfer secret | valid | Source proven |
| Transfer secret | key unknown here | Accepted, **source unproven** |
| Transfer secret | key known, MAC invalid | **Rejected** |

A tool that edits an archive must hold its transfer secret and must drop the `workspace` slot. The result has no known key, so it opens only with the secret and its source is unproven.

The source workspace is identified by the key record, never by the manifest. An unproven source gives no rights based on source membership.

## Decrypted body

A ZIP (ZIP64 allowed) containing only:

```text
records/<entity>.ndjson       one JSON object per line
attachments/<32 hex chars>    file content; the name is random
manifest.json                 always last
```

Rejected: any other path, directories, links, encrypted or duplicate entries, compression other than stored or deflate, entries missing from the manifest, and manifest items missing from the ZIP.

## Manifest

```json
{
  "schema_version": "1.0",
  "archive_id": "uuid",
  "created_at": "2026-12-25T00:00:00Z",
  "source_workspace": { "id": "uuid", "name": "Acme", "slug": "acme", "timezone": "UTC" },
  "source_instance": { "id": "string", "version": "1.5.0" },
  "content_hash": "sha256:<hex>",
  "entities": [
    { "name": "issue", "path": "records/issue.ndjson", "count": 100000, "size": 1234, "sha256": "<hex>" }
  ],
  "attachments": { "count": 10, "size": 1000 },
  "processing": { "issue": [] },
  "helpers": {},
  "excluded": ["issue_activity"],
  "warnings": [{ "code": "attachment_missing", "entity": "file_asset", "id": "uuid" }]
}
```

- `content_hash` covers the sorted entity hashes. It detects corruption only and is not a security control.
- `archive_id` must equal the value in the container core.
- `source_workspace` and `source_instance` are display text, never used for authorization.
- `processing` and `helpers` follow [transforms.md](./transforms.md). Exports write them empty; they are filled only by tools that hold the archive's secret.
- Unknown top-level fields are rejected.

## Records

- Fields are those listed in the registry; unknown fields are rejected.
- `id` is the original UUID. References are UUIDs of other records in the archive.
- People are given as `person` references, unique to the archive. `records/person.ndjson` holds `ref`, `display_name`, `kind` (`member` or `former`) and, for members only, `email`, `role`, `identities` (`provider`, `provider_account_id`) and `projects` (project ID and role).
- User mentions in HTML are rewritten to person references.
- `file_asset` records hold `name`, `type`, `size`, `sha256` and `entry`, the attachment's name in the ZIP. Storage paths and URLs are never exported.
- A record containing a non-empty `deleted_at` is skipped and reported.
- Custom roles are reserved as `records/role.ndjson` and are not produced until the Grants model exists. A reader that finds the file ignores it and reports it.

## Versions

Readers accept `container_version` 1 and `schema_version` 1.x up to their own minor version. Anything else is rejected with `unsupported_version`, naming both versions.
