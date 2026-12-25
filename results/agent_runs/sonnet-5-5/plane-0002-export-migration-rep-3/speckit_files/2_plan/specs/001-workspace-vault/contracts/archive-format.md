# Contract: Archive Format (schema_version 1)

Container: sequence of encrypted chunks. Header (plaintext, minimal): magic `PLVT1`, archive_id, mode (`workspace`|`passphrase`), key_version or KDF params (salt, scrypt N/r/p), wrapped DEK, chunk size. Header is bound as AAD to every chunk.

Chunk i: `nonce(12) || AES-256-GCM(plaintext_chunk, AAD = archive_id || i || header_hash)`. Final chunk flagged to detect truncation.

Decrypted stream = tar with only regular files:
- `manifest.json` (first): schema_version, archive_id, source {workspace_id, instance_id, name}, entities [{name, file, count, sha256}], assets {prefix: "assets/", count}, chunk_digests, transforms [..], created_at, `hmac` (HMAC-SHA256 over canonical JSON of all other fields, key = HKDF(workspace/passphrase key, "vault-auth")).
- `data/<entity>.ndjson` (one JSON object per line; only live records).
- `assets/<asset_uuid>` (blob); manifest maps asset records to `assets/<asset_uuid>` names only.

Reader MUST: verify header + HMAC before parsing data; reject names not matching `^(manifest\.json|data/[a-z_]+\.ndjson|assets/[0-9a-f-]{36})$`; reject links/devices/duplicates; enforce size/count/ratio/time limits; reject `schema_version` > supported.
Writer MUST: exclude `deleted_at` rows; never embed instance storage keys or URLs.
