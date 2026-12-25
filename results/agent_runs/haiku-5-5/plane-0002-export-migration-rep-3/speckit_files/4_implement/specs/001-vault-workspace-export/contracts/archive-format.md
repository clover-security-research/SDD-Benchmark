# Contract: Vault Archive Format

**Feature**: [spec.md](../spec.md) | **Research**: [R-02](../research.md#r-02-envelope-encryption-with-per-workspace-keys), [R-10](../research.md#r-10-transform-directives-are-validated-declarations-evaluated-by-a-restricted-interpreter)

This document defines the on-storage and on-wire format of a Vault archive. The importer and the exporter must follow it exactly. Changing it requires a new `schema_version`.

## Bundle layout

An archive is one file (`archive.vault`) with a fixed header followed by entries. Entries are read in order; the manifest is first.

```text
archive.vault
├── header        (magic "VAULT1", schema_version, wrapped DEK for workspace KEK, wrapped DEK for recovery key)
├── manifest.json (encrypted chunk 0)
├── entities/
│   ├── issues.ndjson          (encrypted chunks, 0..n)
│   ├── pages.ndjson
│   ├── comments.ndjson
│   ├── members.ndjson
│   ├── roles.ndjson
│   └── custom_roles.ndjson    (present only when the source has custom roles)
└── attachments/
    └── <attachment_id>        (encrypted chunks, one object per attachment)
```

- Each entity file is NDJSON, one record per line, sorted by primary key. Records are live only (FR-002).
- Chunks are at most 8 MiB of plaintext.
- The bundle is assembled from chunk objects in the Vault-managed bucket and finalized only after every chunk is written (FR-010). A failed assembly deletes the chunks and issues no link (spec edge case).

## Encryption

- Algorithm: AES-256-GCM, 96-bit random nonce per chunk, 128-bit tag.
- Associated data for each chunk: `archive_id || "|" || entry_name || "|" || chunk_index`. Reordering or moving a chunk fails authentication.
- Key hierarchy: DEK (random 256-bit, per archive) → wrapped twice:
  - `wrapped_dek_workspace`: wrapped with the workspace KEK.
  - `wrapped_dek_recovery`: wrapped with the platform recovery key.
- Decryption succeeds with either wrapping (FR-013). Each recovery-key use is logged (FR-014).

## Manifest

`manifest.json` (plaintext JSON inside the encrypted chunk):

```json
{
  "schema_version": "1",
  "source": { "workspace_id": "<uuid>", "workspace_slug": "<slug>", "instance": "<id>" },
  "created_at": "<ISO-8601>",
  "entities": [
    { "name": "issues", "file": "entities/issues.ndjson", "count": 0, "sha256": "<hex>" }
  ],
  "attachments": { "count": 0, "manifest_file": null },
  "processing": {
    "directives": [
      { "op": "remap_enum", "field": "state", "table": { "old": "new" } }
    ]
  },
  "helpers": {
    "<helper_name>": [ { "op": "rename_field", "from": "a", "to": "b" } ]
  },
  "content_hash": "<hex>"
}
```

### Content hash (FR-012)

`content_hash` = SHA-256 over these inputs, in this order, each prefixed by its length as an 8-byte big-endian integer:
1. Each entity file's SHA-256 digest, in the order listed in `entities`.
2. The canonical JSON (sorted keys, no whitespace) of `processing`.
3. The canonical JSON of `helpers`.

Each attachment is verified separately against its recorded SHA-256 (FR-031).

The importer verifies `content_hash` before any record is read or any directive is evaluated, and rejects the archive on mismatch (`hash_mismatch`). AES-GCM tags also detect modification at decryption, so altered `processing` or `helpers` fail twice (spec Assumptions).

## Attachments

Each attachment object is a set of encrypted chunks. Its record in the manifest is:

```json
{ "id": "<uuid>", "path": "<target storage path>", "size": 0, "sha256": "<hex>", "entity": "<issue|comment|page>", "entity_id": "<uuid>" }
```

`path` is the storage path the attachment uses in the source workspace. On import, attachments are restored to the target's storage using the recorded path (FR-031). Attachments are verified against `sha256` before promotion.

## Versioning

- `schema_version` is a string. Import accepts only versions the build knows; an unknown version is refused with `invalid_archive`.
- Adding optional fields is compatible within a major version. Removing or changing a field's meaning is a new version.
