# Contract: Vault Archive Format v1 (`.plvault`)

The archive is the interface between exporting and importing instances, and between Plane and customer tooling (`vault_decrypt`). Research: R-05, R-06, R-12.

## 1. Outer layout

```
+---------------------------+
| Header (variable, ≤ 4 KiB)|   plaintext, authenticated as AAD of every segment
+---------------------------+
| Segment 0 ciphertext+tag  |   AES-256-GCM, plaintext ≤ 1 MiB, tag 16 B
| Segment 1 …               |
| Segment N (last)          |
+---------------------------+
```

### Header

All integers are big-endian.

| Offset | Size | Field |
|--------|------|-------|
| 0 | 8 | Magic `PLVAULT\x00` |
| 8 | 2 | `format_version` = `1` |
| 10 | 1 | `protection`: `1` platform, `2` passphrase, `3` recipient |
| 11 | 16 | `archive_id` (UUID bytes) |
| 27 | 16 | `source_workspace_id` |
| 43 | 7 | `nonce_prefix` (random) |
| 50 | 4 | `segment_size` (= 1,048,576) |
| 54 | 2 | `key_block_len` = L |
| 56 | L | `key_block` (CBOR-free fixed TLV, see below) |

`key_block` is a sequence of TLV items (`type:1, len:2, value`):

| Type | Present when | Value |
|------|--------------|-------|
| `0x01` WKEK-wrapped DEK | platform, recipient | `key_ref_id` (16 B, a `VaultWorkspaceKey.id`) ‖ wrapped DEK (provider ciphertext) |
| `0x02` scrypt params | passphrase | `salt` (16 B) ‖ `log2_n` (1 B, = 17) ‖ `r` (1 B, = 8) ‖ `p` (1 B, = 1) ‖ AES-KW(DEK) under the scrypt key (40 B) |
| `0x03` recipient wrap | recipient | `recipient_fingerprint` (32 B) ‖ `ephemeral_pub` (32 B) ‖ `nonce` (12 B) ‖ AES-GCM(DEK) (48 B). KEK = HKDF-SHA256(X25519(eph, recipient), salt=archive_id, info="plane-vault/recipient/v1") |
| `0x04` recovery wrap | platform/recipient, recovery opted in | `recovery_key_id` (16 B) ‖ wrapped DEK |

Unknown TLV types cause rejection: `archive_unknown_version`.

### Segments

- Nonce = `nonce_prefix` (7 B) ‖ `counter` (4 B, starting at 0) ‖ `last_flag` (1 B: `0x00`, or `0x01` for the last segment).
- AAD = the full header bytes.
- A stream that ends without a segment carrying `last_flag=1` is rejected (`archive_authenticity_failed`), as is data after the last segment, and so is any tag failure.
- A wrong key fails on segment 0 and is reported as `archive_wrong_key`.

## 2. Inner layout (plaintext tar, POSIX ustar)

Member names must match exactly one of these patterns. Anything else is rejected:

```
manifest.json
data/<entity>/<NNNNN>.jsonl.gz      entity ∈ registry names, ^[a-z_]{1,48}$; NNNNN zero-padded chunk index
files/<sha256-hex>                  64 lowercase hex chars
manifest.sig                        must be the LAST member
```

Further rules on members:
- Only regular files (`REGTYPE`) are accepted. Symlinks, hardlinks, devices, FIFOs, directories, sparse files and PAX/GNU long-name extensions are refused, since the patterns never need more than 100 characters.
- Names must be unique.
- `mode`, `uid`, `gid` and `mtime` are ignored.

### `manifest.json`

UTF-8 canonical JSON: sorted keys, no insignificant whitespace, max 64 MiB.

```json
{
  "format_version": 1,
  "schema_version": "0126_vault",
  "archive_id": "uuid",
  "created_at": "2026-11-27T02:00:00Z",
  "source": { "instance_id": "uuid", "workspace": { "id": "uuid", "slug": "acme", "name": "Acme" } },
  "entities": [ { "name": "project", "chunks": ["data/project/00000.jsonl.gz"], "count": 12 }, … ],
  "members_files": { "data/project/00000.jsonl.gz": { "sha256": "…", "size": 1234, "uncompressed_size": 9876 }, … },
  "files": { "<sha256>": { "size": 2048, "original_name": "spec.pdf", "mime": "application/pdf",
                          "entity": "file_asset", "entity_id": "uuid" } },
  "members": [ { "email": "a@acme.com", "display_name": "A", "workspace_role": 20, "email_verified": true,
                 "sso": { "provider": "google", "subject": "…" } | null,
                 "project_roles": [ { "project_id": "uuid", "role": 15 } ] } ],
  "transform": { "rules": [ … ], "helpers": { … } }
}
```

The export **never** writes storage paths, presigned URLs, tokens, API keys, webhook secrets, or Vault configuration into the manifest or data.

### `data/<entity>/<NNNNN>.jsonl.gz`

- gzip of JSON Lines, ≤ 10,000 records per chunk.
- Each record contains only the registry's export allow-list fields for that entity.
- UUID foreign keys are strings.
- File references use `{"$file": "<sha256>"}`.
- Soft-deleted records are never written (FR-006). An importer that finds `deleted_at != null` skips and reports the record (FR-026).

### `manifest.sig`

`HMAC-SHA256(key = HKDF-SHA256(DEK, salt=archive_id, info="plane-vault/manifest-mac/v1"), msg = manifest.json bytes)`. Raw 32 bytes.

## 3. Verification order (import pass 1)

Import must check these in order. The first failure aborts the import before any write:

1. The header magic, version and TLV types must be known. The DEK is unwrapped using whichever of these the source and caller provide: the KeyProvider, the passphrase, or (in `vault_decrypt` only) the recipient private key.
2. Decrypt all segments to scratch. Every tag must verify, and the final-segment flag must be present.
3. Scan tar headers: patterns, types, uniqueness, count, `manifest.sig` last.
4. Verify `manifest.sig` against `manifest.json`.
5. For each member listed in the manifest, check its SHA-256 and size. No member may exist without a manifest entry, and no manifest entry may lack its member. Each `files/<sha>` member must hash to its own name.
6. Decompression bombs: for each gzip member, the decompressed size must be ≤ `uncompressed_size`, ≤ 100 × the compressed size, and the running total ≤ 50 GB.
7. `schema_version` must be supported, and every entity must be in the registry.
8. Validate every transform rule and helper ([transform-dsl.md](./transform-dsl.md)).
9. Scan the data. Every `{"$file"}` must reference an entry in `files`. Any string field named like a storage path (`asset`, `key`, `url` on `file_asset`) is ignored, since files come only from `files/` (FR-023).

## 4. Customer tooling

`apps/api/plane/utils/vault/cli/` ships two standalone scripts:
- **`vault_keygen.py`**: writes an X25519 keypair (PEM). The public key is base64-encoded for registration.
- **`vault_decrypt.py`**: decrypts a `recipient` or `passphrase` archive to a tar. With `--to-passphrase`, it re-protects the archive as a `passphrase` archive for import on another instance.

Both depend only on the Python stdlib and `cryptography`. They are also exposed as `manage.py vault_decrypt` and `manage.py vault_keygen`.
