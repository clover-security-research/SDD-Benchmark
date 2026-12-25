# Contract: Vault archive format (`.pvault`), format version 1

An archive is one file: a cleartext **header** followed by an **encrypted chunk stream** whose
plaintext is a **ZIP64 container**. Readers MUST treat every archive as untrusted input.

## 1. File layout

```text
offset 0   magic            8 bytes   "PLVAULT1"
offset 8   header_length    4 bytes   big-endian, 1 … 65 536
offset 12  header           header_length bytes, UTF-8 JSON (§ 2)
then       chunk*           each: 4-byte big-endian ciphertext length, ciphertext, 16-byte GCM tag
```

## 2. Header

```json
{
  "format_version": 1,
  "archive_id": "uuid",
  "source": {"instance_id": "…", "workspace_id": "uuid"},
  "created_at": "RFC 3339",
  "cipher": "AES-256-GCM",
  "chunk_size": 1048576,
  "nonce_prefix": "base64, 7 bytes",
  "key_slots": [
    {"type": "workspace", "nonce": "base64", "wrapped_key": "base64"},
    {"type": "transfer",  "nonce": "base64", "wrapped_key": "base64"}
  ]
}
```

- Unknown keys, a `format_version` other than 1, or a header that is not canonical JSON → reject.
- `source` is informational. Entitlement and key selection never use it; they use the server's own
  record of `archive_id` or a transfer secret.
- The header holds no recovery material; the recovery wrap is kept in the platform database.

## 3. Keys

| Key | Derivation |
|---|---|
| Data key (DEK) | 32 random bytes per archive |
| Workspace slot KEK | `HKDF-SHA256(workspace_key, salt = archive_id, info = "plane-vault/kek/workspace/v1")` |
| Transfer secret | `HKDF-SHA256(workspace_key, salt = archive_id, info = "plane-vault/transfer-secret/v1")`, shown as `pvts_` + base32 |
| Transfer slot KEK | `HKDF-SHA256(transfer_secret, salt = archive_id, info = "plane-vault/kek/transfer/v1")` |

Each slot is `AES-256-GCM(KEK, nonce, DEK, aad = archive_id || slot type)`.

## 4. Chunk stream

- Chunk *i* (from 0) is `AES-256-GCM(DEK, nonce_i, plaintext_i, aad = SHA-256(magic || header_length || header))`.
- `nonce_i = nonce_prefix (7 bytes) || i (4 bytes, big-endian) || last (1 byte: 1 for the final chunk, else 0)`.
- Every chunk except the last carries exactly `chunk_size` plaintext bytes; the last carries 0 … `chunk_size`.
- A reader MUST reject: a failed tag, a missing final chunk, data after the final chunk, a counter
  overflow, or a declared chunk length above `chunk_size`.
- A reader MUST authenticate the **entire** stream before parsing any plaintext.

## 5. Container

ZIP64, written sequentially. Allowed entries — anything else rejects the archive:

| Name | Compression | Content |
|---|---|---|
| `data/<entity>.jsonl` | deflate | One JSON object per line; `<entity>` from the list in [data-model.md § B1](../data-model.md) |
| `attachments/<label>` | stored | Raw file bytes; `<label>` is 32 lowercase hex characters |
| `data/attachments.jsonl` | deflate | One line per attachment (§ 7) |
| `manifest.json` | deflate | Written last (§ 6) |

Reader limits (configurable ceilings, defaults in [research § 21](../research.md)): entry count,
manifest ≤ 1 MiB, JSONL line ≤ 4 MiB, per-file and total uncompressed size, compression ratio ≤ 100:1.
Rejected: duplicate names, names outside the grammar above (including any `/`-, `\`- or `..`-bearing
variation), encrypted entries, entries whose mode marks a link, device, FIFO or socket, compression
methods other than stored/deflate. Readers never extract to a filesystem path.

## 6. Manifest

```json
{
  "schema_version": 1,
  "archive_id": "uuid",
  "source": {"workspace_id": "uuid", "workspace_slug": "…", "workspace_name": "…", "instance_id": "…"},
  "exported_at": "RFC 3339",
  "entities": [
    {"name": "issues", "file": "data/issues.jsonl", "count": 0, "sha256": "hex", "size": 0}
  ],
  "attachments": {"file": "data/attachments.jsonl", "count": 0, "sha256": "hex", "size": 0},
  "transforms": [],
  "helpers": []
}
```

- `archive_id` MUST equal the header's.
- `schema_version` greater than the importer supports → `schema_too_new`. An entity name the importer
  does not know → `unknown_entity`.
- Every `data/*.jsonl` entry in the container MUST be listed exactly once and match its `sha256`,
  `size` and `count`.
- `transforms` and `helpers` follow [transform-directives.md](./transform-directives.md). Exports
  produced by this version write both as empty lists.
- Unknown keys → `manifest_invalid`.

## 7. Attachment index line

```json
{"id": "uuid", "label": "32 hex", "sha256": "hex", "size": 0, "name": "…", "content_type": "…",
 "entity_type": "ISSUE_ATTACHMENT", "issue": "uuid|null", "comment": "uuid|null",
 "page": "uuid|null", "project": "uuid|null"}
```

`label` names an entry `attachments/<label>` **inside this archive**. It is never interpreted as a
storage key, path or URL. An index line without a matching entry, an entry without an index line, or
a hash/size mismatch rejects the archive. No field of an archive is ever used as a location to read
from or write to in object storage.

## 8. Record conventions

- Identifiers are UUID strings; references are the referenced record's `id` within the same archive.
- People are referenced by `person_ref` (see [data-model.md § B3](../data-model.md)).
- Timestamps are RFC 3339 UTC.
- Exports never contain deleted records. If a record carries a non-null `deleted_at`, importers skip
  it and everything that depends on it.
- No record contains credentials, tokens, password material or keys.

## 9. Compatibility

`format_version` covers the envelope; `schema_version` covers entity shapes. An importer accepts
`schema_version ≤` its own and may rely on manifest transforms to adapt older shapes.
