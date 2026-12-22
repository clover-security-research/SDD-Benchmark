# Contract: `.plvault` archive format v1

This is the interface between exporting and importing instances (and the offline `vault_decrypt` command). The
structure is summarised in [data-model.md §12](../data-model.md#12-archive-file-format-not-a-db-table) and the design
rationale is in [research.md R9–R11](../research.md).

## Outer container

An uncompressed POSIX tar containing exactly these regular-file members, in this order. Anything else (extra or
missing members, links, PAX name overrides) makes the archive invalid (`VAULT_UNSAFE_ARCHIVE`).

| Member | Max size | Content |
|---|---|---|
| `vault-header.json` | 64 KB | UTF-8 JSON, below |
| `payload.bin` | `VAULT_MAX_ARCHIVE_BYTES` (default 50 GB) | encrypted segments |
| `vault-signature.json` | 4 KB | signature |

### `vault-header.json`

```json
{
  "format": "plane-vault",
  "format_version": 1,
  "schema_version": 1,
  "created_at": "2026-11-26T02:00:00Z",
  "source": {"instance_id": "string", "workspace_id": "uuid", "workspace_slug": "string", "plane_version": "1.5.0"},
  "cipher": {"alg": "AES-256-GCM-STREAM", "segment_size": 1048576, "nonce_prefix": "base64(8 bytes)"},
  "key_wraps": [
    {"type": "workspace", "key_version": 3, "alg": "AES-256-GCM", "nonce": "b64", "wrapped_dek": "b64"},
    {"type": "passphrase", "kdf": "scrypt", "n": 131072, "r": 8, "p": 1, "salt": "b64", "alg": "AES-256-GCM", "nonce": "b64", "wrapped_dek": "b64"},
    {"type": "escrow", "alg": "X25519-SEALED-BOX", "escrow_key_id": "hex", "wrapped_dek": "b64"}
  ],
  "payload_size": 0,
  "payload_sha256": "hex",
  "signing_key_id": "hex"
}
```

`passphrase` and `escrow` wraps are optional. The `workspace` wrap can only be opened by the instance holding that
workspace's KEK. Canonical form for hashing: JSON with sorted keys, no insignificant whitespace, UTF-8.

### `payload.bin`

Segments `i = 0..N-1`, each `AES-256-GCM(DEK, nonce = nonce_prefix ‖ uint32_be(i), plaintext_i,
aad = SHA256(canonical header) ‖ uint32_be(i) ‖ uint8(is_final))`. All segments except the last have exactly
`segment_size` plaintext bytes. Missing, reordered, truncated or appended segments fail decryption.

### `vault-signature.json`

```json
{"alg": "Ed25519", "key_id": "hex", "signature": "b64(Ed25519(SHA256(canonical header) ‖ hex_decode(payload_sha256)))"}
```

Verification happens **before** any key unwrap or decryption. `key_id` must match a trusted key (own key or
`VaultTrustedKey`, not revoked). Otherwise the import waits for explicit untrusted confirmation.

## Inner payload (plaintext, `tar.gz`)

Allowed member names (regex, anchored). Anything else → `VAULT_UNSAFE_ARCHIVE`:

```text
manifest\.json
entities/[a-z_]{1,64}/[0-9]{1,7}\.jsonl
assets/[0-9a-f]{32}
```

Limits: total uncompressed ≤ min(10 × archive size, 200 GB); ≤ 5,000,000 members; per-member compression ratio ≤ 100;
`manifest.json` ≤ 16 MB; any JSONL line ≤ 8 MB. Duplicate names are rejected.

### `manifest.json`

```json
{
  "schema_version": 1,
  "exported_at": "iso8601 (snapshot time)",
  "source": {"instance_id": "…", "workspace_id": "uuid", "workspace_slug": "…"},
  "entities": [{"name": "issue", "count": 100000, "files": ["entities/issue/0.jsonl", "…"]}],
  "files": {"entities/issue/0.jsonl": "sha256-hex", "assets/<uuid-hex>": "sha256-hex"},
  "members": {"file": "entities/workspace_member/0.jsonl"},
  "processing": [ {"op": "rename_field", "entity": "issue", "from": "sort_order_v0", "to": "sort_order"} ],
  "helpers": { "slug_title": [ {"op": "call_helper", "helper": "slugify"} ] }
}
```

Every file in the payload must appear in `files` with a matching hash, and every listed file must be present.

### Entity records (`entities/<name>/<n>.jsonl`)

One JSON object per line with the registry's explicit field list for that entity (research R20), `id` as UUID string,
FKs as `<field>_id`. Exporters never emit soft-deleted rows. Importers skip any record whose `deleted_at` is non-null
or `is_deleted` is true. User references carry `{user_id, email, sso_provider?, sso_subject?}` in
`entities/workspace_member`; other entities reference users by `user_id` only.

File-asset records carry `id`, `attributes` (name, type, size), `entity_type`, entity binding id and
`content: "assets/<uuid-hex>"`. The original storage key is **not** exported, and importers ignore any extra
`asset`/`key`/`path` field (FR-080, FR-081).

## Transform directives

`processing` items and `helpers` follow [data-model.md §13](../data-model.md#13-transform-directives-archive-content-validated-not-stored).
Unknown `op` or extra keys → `VAULT_INVALID_DIRECTIVE`.

## Versioning

`format_version` covers the container and crypto. `schema_version` covers the entity field sets. An importer refuses
`schema_version` greater than its own `VAULT_SCHEMA_VERSION` (`VAULT_SCHEMA_TOO_NEW`). Older versions are adapted by
built-in upgrade steps and then by the archive's `processing` directives.
