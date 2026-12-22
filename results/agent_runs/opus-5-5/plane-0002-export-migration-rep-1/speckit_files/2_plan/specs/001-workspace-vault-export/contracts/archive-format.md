# Contract: `.plvault` Archive Format, version 1

**Feature**: `001-workspace-vault-export` | Rationale: [../research.md](../research.md) R7, R8, R12

This is the external interface between exporting and importing instances, and for customers who decrypt archives offline with their transfer secret. Little-endian unless stated. "Canonical JSON" = UTF-8, keys sorted, no insignificant whitespace, no floats in envelope fields.

## 1. File layout

```text
offset  size  field
0       8     magic = "PLVAULT\0"
8       2     format_version (uint16) = 1
10      4     envelope_length (uint32, ≤ 65536)
14      n     envelope (canonical JSON, n = envelope_length)
14+n    …     body = sequence of encrypted segments (§4)
```

An importer MUST reject: wrong magic; `format_version` > supported (`upgrade_required`); `envelope_length` > 65536; total file size > `VAULT_MAX_ARCHIVE_BYTES`.

## 2. Envelope

```json
{
  "format_version": 1,
  "archive_id": "uuid",
  "created_at": "2026-11-22T10:00:00Z",
  "schema_version": 1,
  "source": {"instance_id": "uuid", "workspace_id": "uuid", "workspace_slug": "acme"},
  "signer": {"key_id": "<sha256 hex of raw public key>", "alg": "Ed25519", "public_key": "<base64 32 bytes>"},
  "cipher": {"alg": "AES-256-GCM-STREAM", "segment_size": 1048576, "nonce_prefix": "<base64 8 bytes>"},
  "key_wraps": [
    {"type": "workspace", "provider": "aws_kms|local", "key_ref": "<opaque>", "wrapped_key": "<base64>"},
    {"type": "transfer", "kdf": "argon2id", "salt": "<base64 16>", "m_kib": 65536, "t": 3, "p": 4,
     "nonce": "<base64 12>", "wrapped_key": "<base64>"}
  ],
  "ciphertext": {"length": 123456789, "sha256": "<hex>"},
  "manifest_sha256": "<hex of plaintext manifest.json>",
  "signature": "<base64 Ed25519 signature>"
}
```

- `signature` = Ed25519 over canonical JSON of the envelope **with the `signature` key removed**. It therefore covers the ciphertext hash, the manifest hash, the key wraps and the source identity (FR-050).
- `transfer` wrap is present only when a transfer/recovery secret was set. KDF parameters have importer-enforced bounds (`m_kib ≤ 262144`, `t ≤ 10`, `p ≤ 8`) to stop KDF-cost DoS.
- `transfer` `wrapped_key` = AES-256-GCM(key = Argon2id(secret, salt), nonce, plaintext = data key, AAD = `archive_id`).
- `workspace` wrap is opaque to other instances; only the instance whose key provider produced it can unwrap.

## 3. Trust and verification order (importer)

1. Parse header and envelope; enforce limits.
2. Signer trust: `signer.key_id` is one of this instance's `VaultSigningKey` rows, **or** in `VaultTrustedSource` for the target workspace/instance, **or** the request supplies a transfer secret (FR-052). Else `untrusted_source`.
3. Verify `signature` with `signer.public_key` (and that `key_id` = SHA-256 of that key). Else `signature_invalid`.
4. Unwrap the data key: `workspace` wrap only if this instance produced it **and** the initiator passes `can_manage_exports` on `source.workspace_id` (FR-042); otherwise the `transfer` wrap with the supplied secret. Else `decrypt_not_authorized`.
5. Stream-decrypt (§4) while hashing the ciphertext; at end, length and SHA-256 MUST equal `ciphertext`. Else `tampered_entry`.
6. Safe-read the inner tar (§5); hash each entry.
7. `manifest.json` SHA-256 MUST equal `manifest_sha256`; the set of inner entries MUST equal the manifest inventory exactly, with matching hashes/sizes. Else `tampered_entry` / `missing_entry` / `unexpected_entry`.

No database write or storage write outside the import's private work area happens before step 7 succeeds (SC-006).

## 4. Encrypted body (AES-256-GCM STREAM)

- Plaintext (the inner tar) is split into segments of `segment_size` bytes (last may be shorter, never empty unless the plaintext is empty).
- Segment *i* (0-based): `nonce = nonce_prefix (8) ‖ uint32_be(i)`, `AAD = archive_id_bytes (16) ‖ uint8(is_last)`, output = ciphertext ‖ 16-byte tag.
- Decryption fails closed on any tag failure, on a missing last-flag segment (truncation), or on data after the last segment.

## 5. Inner archive (plaintext tar, POSIX ustar/pax, uncompressed)

Allowed member names (full-string match), regular files only:

```text
manifest.json
data/<entity>/<seq>.jsonl.gz        entity = ^[a-z_]{1,64}$, seq = ^\d{1,6}$
assets/<asset_id>                   asset_id = UUID (lower-case, hyphenated)
```

Rejected (`unsafe_entry`): symlinks, hardlinks, devices, FIFOs, absolute paths, `..`, backslashes, NUL, names outside the pattern, duplicate names. Limits: entries ≤ `VAULT_MAX_ENTRIES` (2,000,000), per-entry gzip expansion ratio ≤ 100, total decompressed ≤ 4 × `VAULT_MAX_ARCHIVE_BYTES`.

## 6. `manifest.json`

```json
{
  "schema_version": 1,
  "archive_id": "uuid",
  "source": {"instance_id": "uuid", "workspace_id": "uuid", "workspace_name": "Acme", "plane_version": "1.5.0"},
  "exported_at": "…",
  "entities": {
    "issue": {"rows": 100000, "files": [{"name": "data/issue/0.jsonl.gz", "sha256": "…", "size": 123, "rows": 5000}]}
  },
  "assets": [{"name": "assets/<uuid>", "sha256": "…", "size": 1234, "entity": "issue_attachment", "record_id": "uuid",
              "content_type": "image/png", "label": "original-filename.png"}],
  "roles": {"workspace_roles": {"admin": 20, "member": 15, "guest": 5}, "custom_roles": [], "export_grants": [{"member_ref": "uuid"}]},
  "transforms": {"directives": [], "helpers": {}}
}
```

- `assets[].label` is a display label only. Importers MUST NOT use it (or any manifest field) as a storage path (FR-048); bytes come from the `assets/<uuid>` entry, destination keys are chosen by the importer.
- `transforms` follows [transform-dsl.md](./transform-dsl.md).

## 7. Entity data rows (`data/<entity>/*.jsonl.gz`)

One JSON object per line: `{"id": uuid, ...live fields..., "deleted_at": null}`. Rules:

- Exporters never emit rows with non-null `deleted_at` or whose parent is soft-deleted/archived (FR-020–FR-022). Importers nevertheless drop any row with non-null `deleted_at` and count it (FR-024).
- Foreign keys are ids of rows in the same archive (or null). `workspace_id` is present for information only and is ignored by importers. Users are referenced by `member_ref` ids into the `workspace_member` entity, which carries `email`, `email_verified`, `display_name`, `role`, `sso_subject_hint`.
- v1 entity names: `project`, `project_member`, `state`, `label`, `estimate`, `estimate_point`, `issue_type`, `issue`, `issue_assignee`, `issue_label`, `issue_relation`, `issue_link`, `issue_comment`, `comment_reaction`, `issue_reaction`, `issue_attachment`, `issue_activity`, `issue_subscriber`, `cycle`, `cycle_issue`, `module`, `module_issue`, `module_link`, `page`, `project_page`, `page_label`, `issue_view`, `intake`, `intake_issue`, `sticky`, `workspace_member`, `file_asset`. The exporter registry test (research R11) is the source of truth; additions bump `schema_version` only if they are breaking.

## 8. Versioning

- `format_version` changes on container/crypto changes; `schema_version` on breaking data changes. Importers support `schema_version` ≤ current; older versions are upgraded with built-in migrations and archive transforms; newer → `upgrade_required`.
