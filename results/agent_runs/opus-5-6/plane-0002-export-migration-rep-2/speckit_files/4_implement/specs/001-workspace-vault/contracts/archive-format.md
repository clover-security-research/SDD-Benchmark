# Contract: `.plane` archive, format version 1

All integers are big-endian. JSON is UTF-8, keys sorted, no insignificant whitespace, no duplicate keys, no NaN.

```text
magic         8 bytes   "PLNVAULT"
header_len    u32       ≤ 65,536
header        JSON
segments      concatenated ciphertext
table         segment_count × (length u32, sha256 32 bytes)
signature     64 bytes  Ed25519
footer        table_offset u64 · segment_count u32 · format_version u16 · magic 8 bytes
```

## Header (readable without a key)

`format_version`, `archive_id`, `created_at`, `source_instance_id`, `source_workspace_id`, `signer_public_key`,
`cipher` (`AES-256-GCM`), `nonce_prefix` (7 bytes), `manifest_segments` (first index, count), `workspace_slot`
`{key_version, wrapped_dek}`, optional `passphrase_slot` `{kdf_version, salt, recipient_public_key, ephemeral_public_key, wrapped_dek}`.

It contains no workspace name, address or personal data. `source_instance_id` is a label, not evidence: identity is the
signer's fingerprint.

## Encryption

- Each segment is at most 4 MiB of plaintext, encrypted separately.
- Nonce: `nonce_prefix ‖ segment index u32 ‖ final flag u8`. Associated data: SHA-256 of the header bytes and the index.
  Reordering, truncating or splicing segments fails.
- Workspace slot: AES-256-GCM under the workspace key; associated data is `archive_id`, workspace ID and key version.
- Passphrase slot: X25519 with an ephemeral key, HKDF-SHA256 (context `plane-vault-passphrase-v1` and `archive_id`),
  AES-256-GCM. The private key is scrypt(passphrase, salt, N=2^17, r=8, p=1) for `kdf_version` 1. Unknown versions are refused.

## Signature

Ed25519 over `"plane-vault-archive-v1\0" ‖ SHA-256(magic ‖ header_len ‖ header) ‖ SHA-256(table) ‖ footer`.

## Manifest (encrypted, last segments)

```json
{
  "format_version": 1,
  "min_reader_version": 1,
  "archive_id": "…",
  "source": {"workspace_id": "…", "name": "…", "slug": "…", "base_url": "…", "app_version": "…"},
  "snapshot_at": "…",
  "entries": [
    {"name": "data/issues/000001.jsonl.gz", "kind": "records", "entity": "issues",
     "segments": [12, 3], "stored_size": 0, "size": 0, "sha256": "…", "records": 5000},
    {"name": "attachments/<uuid>", "kind": "attachment", "segments": [900, 40], "size": 0, "sha256": "…",
     "label": "diagram.png", "content_type": "image/png"}
  ],
  "counts": {"issues": 100000},
  "transforms": [],
  "helpers": {},
  "warnings": []
}
```

- Entry names must match `data/<entity>/<6 digits>.jsonl.gz` or `attachments/<uuid>`.
- An entry starts on a segment boundary. Every segment belongs to exactly one entry or the manifest: gaps, overlaps,
  duplicates and leftovers are errors.
- `label` is display text only. Original storage locations are not written.

## Reader order (mandatory)

1. Check magic, footer, lengths and version against the real file size.
2. Hash every segment against the table and verify the signature. **No decryption before this succeeds.**
3. Compare the signer: own key, trusted key, or ask the importer.
4. Unwrap the DEK. Own-key archives may use the workspace slot if the caller administers the source now; otherwise the passphrase slot.
5. Decrypt and validate the manifest; check `archive_id` equals the header's.
6. Validate all transforms and helpers.
7. Read entries as streams under the limits in [research §15](../research.md), re-checking each segment's digest.

Failure codes: `not_an_archive`, `damaged`, `signature_invalid`, `unsupported_version` (with the version needed),
`source_not_trusted`, `passphrase_required`, `passphrase_wrong`, `limit_exceeded`, `transform_invalid`.

## Compatibility

Readers accept every `format_version` up to their own through ordered upgrade functions run on plain dictionaries before
transforms. A file whose `min_reader_version` is higher is refused at preview. A stored version 1 fixture stays in the test suite.

## Clarifications made during implementation

- The hash bound into each segment covers the canonical header **without** `manifest_segments`, which is known only when
  everything else is written. The signature covers the complete header. The first upload part is held back and sent last.
- For record entries, `size` and `sha256` describe the uncompressed data and `stored_size` the compressed data.
- Every entry has at least one segment, and entries are listed in file order. A record ID that appears twice is `damaged`.
- The archive's own SHA-256 (job status, webhook, delivery) is computed when the stored file is read back.
- A record may carry `"owner_only": true` (private views, pages and drafts), so that an importer sees how many there are.
- `people` is an entity of its own, made from memberships and from everyone who is named as author or assignee.
