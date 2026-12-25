# Contract: Vault Archive Format, version 1

Implemented in `apps/api/plane/utils/vault/crypto/` and `apps/api/plane/utils/vault/archive/`. Rationale in [research.md](../research.md) R5–R9.

An archive is one file (`.vault`):

```text
┌────────────────────────────────────────────────────────────┐
│ HEADER   (plaintext, authenticated by header MAC)          │
├────────────────────────────────────────────────────────────┤
│ PAYLOAD  segment 0 │ segment 1 │ … │ final segment         │   each: AES-256-GCM
└────────────────────────────────────────────────────────────┘
        payload plaintext = zlib( tar( entries… ) )
```

## 1. Header

```text
magic            8 bytes   "PLNVAULT"
format_version   u16       1
header_len       u32       length of header_json (≤ 65,536; larger → reject)
header_json      UTF-8 JSON, canonical (sorted keys, no insignificant whitespace)
header_mac       32 bytes  HMAC-SHA256(mac_key, magic ‖ format_version ‖ header_len ‖ header_json)
```

`header_json`:

```json
{
  "archive_id": "uuid",
  "created_at": "2026-12-25T10:00:00Z",
  "source": {"instance_id": "…", "app_version": "1.5.0", "workspace_id": "uuid"},
  "segment_size": 1048576,
  "nonce_prefix": "base64(7 bytes)",
  "stanzas": [
    {"type": "workspace", "key_version": 3, "nonce": "b64", "wrapped_dek": "b64"},
    {"type": "passphrase", "kdf": "scrypt", "n": 131072, "r": 8, "p": 1, "salt": "b64",
     "ephemeral_public": "b64", "nonce": "b64", "wrapped_dek": "b64"}
  ]
}
```

- **DEK**: 32 random bytes per archive.
- `mac_key = HKDF-SHA256(DEK, info="plane-vault/v1/header-mac")`; `payload_key = HKDF-SHA256(DEK, info="plane-vault/v1/payload")`.
- `workspace` stanza: `AES-256-GCM(workspace_key[key_version], nonce, DEK, aad = archive_id ‖ workspace_id ‖ key_version)`.
- `passphrase` stanza: private scalar `= scrypt(passphrase, salt, n, r, p)` (clamped X25519 key); DEK sealed to its public key with an ephemeral X25519 key, `HKDF-SHA256(shared, info="plane-vault/v1/passphrase" ‖ ephemeral_public ‖ recipient_public)`, AES-256-GCM, `aad = archive_id`.
- At least one stanza; at most one of each type. Unknown stanza types, unknown header keys, KDF parameters outside `n ∈ {2^15 … 2^20}`, `r = 8`, `p ∈ {1…4}`, or `segment_size ≠ 1048576` → reject. (Bounding KDF parameters prevents an archive from demanding unbounded memory/CPU at unlock.)
- **No recovery stanza exists in the file.** Recovery wraps live only in the platform database (research R8).
- No stanza, and nothing else in the header, contains a workspace key, the KEK, a passphrase, or destination credentials (FR-008, FR-062).

### Opening rules (import)

1. Parse header with the limits above. Any violation → `cannot_open`.
2. Choose a stanza:
   - `workspace` — only if `source.workspace_id` is a workspace on this instance **and** the caller is currently an admin of it, **and** `source.instance_id` is this instance.
   - otherwise `passphrase` (requires `POST …/unlock/`).
3. Unwrap the DEK; verify `header_mac` in constant time. Any failure → `cannot_open` (one indistinguishable category).
4. The header's `source` values are untrusted labels for display and stanza selection only. They never decide the import target or any authorisation other than rule 2.

## 2. Payload segments

- Plaintext is cut into `segment_size` chunks; the last may be shorter and may be empty.
- Segment *i*: `AES-256-GCM(payload_key, nonce = nonce_prefix(7) ‖ counter_be(4) ‖ last_flag(1), aad = archive_id)`; ciphertext ‖ 16-byte tag.
- `last_flag` is `0x01` only on the final segment. A reader that reaches end of input without having authenticated a segment with `last_flag = 1` → reject (truncation). A segment after the final one → reject. Counter must increase by exactly one from 0; maximum 2^32 − 1 segments.
- A reader MUST NOT release a segment's plaintext to the next stage before its tag verifies.

## 3. Compression

zlib (DEFLATE) stream over the tar bytes. The reader counts decompressed output and aborts with `limits_exceeded` when:

| Limit | Default | Setting |
|---|---|---|
| total expanded bytes | 100 GiB | `VAULT_MAX_EXPANDED_BYTES` |
| expansion ratio, overall and over any 64 MiB of output | 100 : 1 | `VAULT_MAX_EXPANSION_RATIO` |

Trailing data after the zlib stream end → reject.

## 4. Entry stream (tar, pax)

Read strictly sequentially. **Entries are never written to a filesystem path**; an entry name selects a handler from a fixed table.

| Order | Name | Content |
|---|---|---|
| first | `manifest.json` | manifest (≤ 16 MiB) |
| then, any order within the group | `records/<type>.ndjson` | one JSON object per line (line ≤ 8 MiB); `<type>` must be listed in the manifest and known to the registry |
| then | `attachments/index.ndjson` | one line per attachment: `{"label": "<uuid>", "record_id": "<uuid>", "size": n, "sha256": "…", "content_type": "…", "file_name": "…"}` |
| then | `attachments/<label>` | raw bytes; `<label>` is a lower-case canonical UUID present in the index |
| last | `summary.json` | per-entry record counts and SHA-256, list of attachments missing at export time |

Reject (`unsafe_structure`) before processing any content when:

- an entry is not a regular file (symlink, hard link, device, FIFO, directory, sparse, or any other type flag), or uses pax/GNU long-name or long-link extensions to carry a name outside the grammar;
- a name does not match exactly `manifest.json`, `summary.json`, `attachments/index.ndjson`, `^records/[a-z_]{1,64}\.ndjson$` or `^attachments/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$` (so `/`-rooted names, `..`, backslashes, NULs and drive prefixes are all impossible);
- a name occurs twice;
- entries are out of the order above, `manifest.json` is not first, or `summary.json` is not last;
- entry count exceeds 2,000,000 (`VAULT_MAX_ENTRIES`), or an entry exceeds its size limit (attachment ≤ instance `FILE_SIZE_LIMIT` → that attachment is *skipped and reported*, not fatal; all other entry limits are fatal);
- an attachment entry has no index line, its size or SHA-256 differs from the index, or an index line names a record not present in `records/file_asset.ndjson`.

An index line with no corresponding `attachments/<label>` entry is permitted only if `summary.json` lists it as missing; the asset record is then skipped and reported.

**Attachment labels are not storage locations** (FR-044). The importer never reads from or writes to a location derived from any archive-supplied string; it generates destination keys itself. The exported `file_asset` record does not include the source storage path, and a record containing such a field fails schema validation (unknown field).

## 5. Manifest

```json
{
  "format_version": 1,
  "archive_id": "uuid (must equal the header's)",
  "created_at": "…",
  "source": {"app_version": "1.5.0", "workspace": {"id": "uuid", "name": "Acme", "slug": "acme"}},
  "record_types": [{"type": "project", "schema_version": 1}, {"type": "issue", "schema_version": 1}],
  "members": [{"person_ref": "p1", "email": "a@example.com", "display_name": "A", "role": 20}],
  "roles": [],
  "helpers": [],
  "instructions": []
}
```

- Unknown top-level keys → reject. `format_version` other than a supported value → `unsupported_version` with a clear message.
- `members[*]`: exactly these four keys. `role` is a requested built-in role value; it is capped on import (research R16). Any other key (for example an instance-level flag, an account id, an external sign-in subject) → reject.
- `roles`: reserved for custom roles; in v1 must be empty or contain only built-in role names. Other content is omitted and reported.
- `helpers`, `instructions`: see [transform-instructions.md](./transform-instructions.md). ≤ 50 helpers, ≤ 200 instructions.
- The manifest is inside the encrypted payload and therefore covered by segment authentication in full (FR-033).

## 6. Records

- Fields per type are exactly the registry's export allow-list for that `schema_version` (after instructions). Unknown fields → reject (`invalid_records`).
- People are referenced by `person_ref` only.
- Records carry their archived `id` and foreign keys as archived ids; they never carry `workspace`/owner fields. Records carrying a non-null `deleted_at` are skipped with their descendants (FR-038); exports never emit that field.
- Never present in any record type: password hashes, session/API tokens, webhook or integration secrets, Vault keys or credentials (FR-008).

## 7. Conformance tests

Unit tests under `apps/api/plane/tests/unit/utils/vault/`:

- round-trip (write → read) with streaming sources and a memory ceiling;
- one test per rejection rule above, from a maintained corpus of hostile archives built by a test helper (SC-006): flipped ciphertext bit, flipped header bit, removed/duplicated/reordered/truncated segments, swapped stanza, oversize header, extreme KDF parameters, traversal names, symlink/hardlink/device entries, duplicate entries, zip-bomb style payloads, entry-count overflow, attachment index pointing at foreign labels or paths, manifest edits (members, roles, instructions, attachment list) with a recomputed inner checksum;
- an archive re-encrypted by an attacker who knows a passphrase (i.e. verification passes) still fails each validation rule — demonstrates FR-034.
