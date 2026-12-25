# Contract: Vault Archive Format

**Feature**: [spec.md](../spec.md) | **Research**: [research.md](../research.md) (R-03, R-04, R-08, R-09)

This is the on-disk and on-wire format of a Vault archive. It is produced by exports and backups and consumed by clone, migrate and restore. Version `schema_version = 1`.

An archive is data only. It contains no code, no evaluated expression and no executable helper (FR-026). Every field below is validated before any record is written (FR-027, SC-006).

---

## 1. Container

A single object, written as one S3 multipart upload. Logical layout:

```text
+-----------------------------------------------+
| Header (plaintext, 64 bytes, fixed)           |
|   magic      8 bytes  "VLTARCH1"              |
|   version    2 bytes  uint16 = 1              |
|   flags      2 bytes  uint16 (bit 0: has key-wrap reference) |
|   archive_id 16 bytes UUID                    |
|   chunk_size 4 bytes  uint32 plaintext bytes  |
|   reserved   32 bytes zero                    |
+-----------------------------------------------+
| Manifest frame                                 |
|   frame_len 4 bytes uint32                    |
|   AEAD(manifest JSON) with AAD = header || "M"|
+-----------------------------------------------+
| Entity-data frames, 0..n                       |
|   frame_len 4 bytes uint32                    |
|   AEAD(chunk plaintext) with AAD = header || uint64 index || "D" |
+-----------------------------------------------+
| Trailer frame                                  |
|   frame_len 4 bytes uint32                    |
|   AEAD(trailer JSON) with AAD = header || "T" |
+-----------------------------------------------+
```

- Each frame is `nonce (12 bytes) || ciphertext || tag (16 bytes)`, AES-256-GCM (research R-04).
- `frame_len` covers `nonce || ciphertext || tag`.
- The trailer repeats `frame_count` and `entity_checksum`. A reader rejects the archive if the trailer is missing, the count differs, or any frame fails authentication.
- Truncation, reordering and frame substitution fail authentication because the index, frame type and archive id are bound in the AAD (SC-006).

### 1.1 Entity checksum (FR-008)

`entity_checksum = SHA-256` over the concatenation of all entity-data plaintext chunks in order, computed at export time. It is written in the manifest and the trailer, and the job row stores the SHA-256 of the complete stored object (`checksum_sha256` on `VaultArchive`, R-03). The importer verifies `entity_checksum` before any directive or write.

A checksum detects accidental change and tampering only when the AEAD layer also passes. It does not authenticate the producer; signatures are an open item (spec Assumptions).

---

## 2. Key reference

The header flag bit 0 indicates that the archive was encrypted under a workspace data key on this instance. For cross-instance archives the importing admin supplies the key for that import only (FR-043). The archive never contains the data key, wrapped or plain.

---

## 3. Manifest (JSON, UTF-8)

Validated with JSON Schema (Draft 2020-12) at `apps/api/plane/utils/vault/schemas/manifest.v1.json` (research R-09).

```json
{
  "schema_version": 1,
  "archive_id": "<uuid>",
  "created_at": "<ISO-8601>",
  "source": { "instance_id": "<string>", "workspace_id": "<uuid>", "workspace_slug": "<slug>" },
  "snapshot_at": "<ISO-8601>",
  "entity_checksum_sha256": "<hex>",
  "entities": [
    { "type": "issue", "count": 0, "frames": [0, 1] },
    { "type": "page", "count": 0, "frames": [] },
    { "type": "issue_comment", "count": 0, "frames": [] },
    { "type": "workspace_member", "count": 0, "frames": [] },
    { "type": "role", "count": 0, "frames": [] },
    { "type": "file_asset", "count": 0, "frames": [] }
  ],
  "assets": [
    { "path": "assets/<uuid>/<name>", "sha256": "<hex>", "size_bytes": 0, "owner_entity": "file_asset", "owner_id": "<uuid>" }
  ],
  "transforms": [
    { "op": "rename_field", "params": { "entity": "issue", "from": "old", "to": "new" } }
  ],
  "helpers": [
    {
      "name": "my_helper",
      "params": ["x"],
      "body": [ { "op": "template", "params": { "template": "$x-suffix", "target": "value" } } ],
      "limits": { "timeout_ms": 50, "max_output_bytes": 4096 }
    }
  ]
}
```

### 3.1 Manifest rules

- `schema_version` must equal a version this build supports; otherwise the archive is rejected.
- `entities` lists the archive's entity types. Entity types outside the supported set are rejected.
- **Asset paths** (FR-039): each `assets[].path` must be relative, normalized, and free of `..`, absolute prefixes and drive letters. A path that resolves outside the target workspace prefix is rejected **before** any asset is copied (spec edge case).
- Soft-deleted records are not part of exports (FR-002), but an archive created outside the exporter may carry them. Each record with a non-null `deleted_at` is skipped and counted in the report (FR-038).
- `transforms` is an ordered list of directives drawn only from the fixed set in §4 (FR-026). Any other `op` rejects the import, and the rejection names the directive index and op (FR-027).
- `helpers` defines custom helpers (§5). Names must not match built-ins (`slugify`, `now`, `uuid`) (FR-029).

---

## 4. Transform directives (FR-026 to FR-028)

A closed set of six operations. Each has a parameter schema. Unknown fields, wrong parameter types, or out-of-bounds values reject the whole import.

| Operation | Parameters | Semantics | Bounds and restrictions |
|-----------|------------|-----------|--------------------------|
| `remap_enum` | `entity` (string), `field` (string), `map` (object of string → string) | Replace enum values on a field | `map` ≤ 256 entries; keys and values ≤ 64 chars; `field` must exist on `entity` |
| `rename_field` | `entity` (string), `from` (string), `to` (string) | Rename a field in the record | Both names must be valid identifiers; `from` must exist; `to` must not already exist |
| `set_order` | `entity` (string), `field` (string), `expr` (string) | Set an ordering value from an expression over `pos` | `expr` grammar: `+ - * //`, parentheses, numeric literals, `pos`. No names other than `pos`, no calls, no attribute access (FR-028). Result must be a finite integer within ±2^53. |
| `template` | `entity` (string), `target` (string), `template` (string) | Build a string field from a template | Only `$name` substitution with names from the record's own fields and built-in helpers; no format-string attribute access; output ≤ 4096 bytes |
| `lookup` | `entity` (string), `target` (string), `path` (string) | Copy a value reached through related fields | `path` is dotted, each segment a known related field of the same archive; ≤ 4 segments; never leaves the workspace (FR-028) |
| `call` | `entity` (string), `target` (string), `helper` (string), `args` (array) | Invoke a built-in or custom helper | `helper` must exist in `built-ins` or the manifest's `helpers`; `args` count must match the helper's `params` |

Validation runs over the whole directive list before any write (FR-027). A directive that references a field that does not exist is rejected at validation with the field and directive named (spec edge case).

---

## 5. Helpers (FR-029, FR-030)

- **Built-in helpers** always available: `slugify(text) -> string`, `now() -> ISO-8601 string`, `uuid() -> uuid string`.
- **Custom helpers** are sequences of the directive operations in §4 (with `target` meaning the helper's return slot), with:
  - name not a built-in name and not already defined in the manifest;
  - call graph acyclic, checked by depth-first search over `call` directives;
  - nesting depth ≤ 3 (a `call` within a `call` within a `call`);
  - no network, filesystem or other external operation (none exists in the operation set);
  - `limits.timeout_ms` (≤ 100) and `limits.max_output_bytes` (≤ 8192), enforced by the evaluator; exceeding a limit rejects the archive (FR-030).

---

## 6. Member identity (FR-031 to FR-033)

Each archived member carries an identifier of either `email` or `sso_subject`, and an archived role and grant list. On import:

- An existing platform user matching the identifier is added with the archived grants, capped at the importing admin's own grants on the target (FR-031). Each reduction is listed in the report.
- An unmatched identifier receives an invitation to the target workspace; no account is created (FR-032).
- Archived custom roles are recreated; a name clash with an existing target role is resolved by suffixing and reported (FR-033). Custom roles depend on the sibling Grants model (research R-10).

---

## 7. Validation order (before any write)

1. Header magic, version, and `archive_id` match the stored record or the uploaded envelope.
2. Object checksum (SHA-256 of the whole stored object) equals `VaultArchive.checksum_sha256` when the archive is stored on this instance.
3. Every frame authenticates; frame count and `entity_checksum` match the trailer (SC-006).
4. Manifest JSON Schema validates; `schema_version` supported.
5. Asset paths are normal and inside the target prefix (FR-039).
6. Each directive validates against its operation schema (FR-027).
7. Helpers validate: names, acyclic calls, depth, limits (FR-029, FR-030).
8. Authorization against the target (FR-034) has passed (checked earlier, before reading content).

Only after step 8 completes does the importer open its write transaction (research R-08).

---

## 8. Compatibility

- A reader must reject any `schema_version` it does not support. Adding optional manifest fields within version 1 is allowed; removing or repurposing fields requires version 2.
- Entity records use the field names of the source instance's model at `schema_version = 1`. Renames across versions are expressed with `rename_field` directives, not by changing the reader.
