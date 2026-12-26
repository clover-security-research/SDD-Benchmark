# Contract: Vault Archive Format (format version 1)

An archive is one file (`.pva`): an **envelope** that encrypts and authenticates a **container**. This contract is what two instances — possibly on different releases — must agree on (FR-040), and what a customer needs to open their own backup outside the platform with the transfer secret (FR-043).

## 1. Envelope

All integers are big-endian.

```text
offset  size        field
0       4           magic            = "PLVA"
4       1           envelope_version = 1
5       4           header_length    (1 … 65536)
9       N           header           UTF-8 JSON, keys sorted, no insignificant whitespace
9+N     …           chunks, repeated until the final chunk:
                      4   ciphertext_length (17 … chunk_size + 16)
                      L   AES-256-GCM ciphertext ‖ 16-byte tag
```

### Header

```json
{
  "archive_id": "uuid",
  "chunk_size": 4194304,
  "cipher": "AES-256-GCM",
  "created_at": "2026-12-26T00:00:00Z",
  "format_version": 1,
  "key_slots": [
    {"type": "workspace", "key_version": 3, "nonce": "base64(12 bytes)", "wrapped_key": "base64(48 bytes)"}
  ],
  "nonce_prefix": "base64(7 bytes)",
  "source_instance": "opaque instance id",
  "source_workspace": "uuid"
}
```

- Unknown header keys, unknown `cipher` values, a `chunk_size` other than a power of two between 64 KiB and 16 MiB, or an empty `key_slots` list → rejected.
- Unknown slot `type` values are ignored (forward compatibility, e.g. a future `recovery` slot); at least one usable slot is required.
- The header is **not secret** and **not trusted**: `source_workspace` and `source_instance` are descriptive and are only used to select a candidate key.

### Keys

| Key | Size | Origin |
|---|---|---|
| Workspace key | 256-bit | Random per workspace and key version; held wrapped by the source instance; equals the payload of that version's transfer secret |
| Data key | 256-bit | Random per archive |

- Slot wrap: `AES-256-GCM(key = workspace key, nonce = slot.nonce, plaintext = data key, aad = "PLVA-slot-v1" ‖ archive_id ‖ source_workspace ‖ key_version)`.
- Chunk seal: `AES-256-GCM(key = data key, nonce = nonce_prefix(7) ‖ counter(4) ‖ final(1), aad = SHA-256(bytes 0 … 9+N))`, where `counter` starts at 0 and increases by 1, and `final` is `0x01` for the last chunk and `0x00` otherwise.
- There is always at least one chunk; the last chunk may hold zero plaintext bytes.

### What a reader must enforce

1. Parse magic, version and header with the size limits above before reading further.
2. Unwrap the data key from a slot; failure → `unverifiable`.
3. Decrypt chunks in order. Any tag failure, a missing final chunk, data after the final chunk, or a counter overflow → `unverifiable`.
4. Enforce the configured maximum archive size on bytes read **and** on plaintext bytes written.
5. Do not interpret any plaintext until the final chunk has authenticated.

Result: any change to the header, any chunk, the chunk order or the length is detected, and producing an acceptable archive requires the workspace key (FR-025, FR-041).

### Transfer secret encoding

`plvts1_<key_version>_<base64url(workspace key)>_<base64url(first 4 bytes of SHA-256 of the preceding text)>`

The checksum only catches copy-paste errors. The secret is never written into an archive, log, webhook or URL.

## 2. Container

The plaintext is a ZIP file (ZIP64 allowed). Writers use deflate for `manifest.json` and `data/` entries and store `assets/` entries uncompressed.

### Layout (exhaustive)

```text
manifest.json
data/<entity>/<part>.jsonl        <entity> from the entity list below; <part> = 5 digits starting at 00001
assets/<asset_ref>                <asset_ref> = 32 lowercase hex characters
```

### What a reader must enforce (FR-030)

| Check | Default limit |
|---|---|
| Entry names match the layout exactly (no other names, no `/` prefix, no `..`, no backslashes, no directories) | — |
| No duplicate names (case-sensitive and case-folded) | — |
| Regular files only (Unix mode bits, if present, must be a regular file); no ZIP-level encryption; compression method stored or deflate only | — |
| Number of entries | 500,000 |
| Total uncompressed size | maximum archive size × 4 |
| Per-entry expansion ratio, checked against declared sizes and again while reading | 100 : 1 |
| `manifest.json` uncompressed size | 8 MiB |
| One JSONL line | 8 MiB |

Entries are opened by name and streamed; nothing is ever extracted to a path taken from the archive. Any violation rejects the import with `structure_limit` and touches nothing outside the job's working directory.

## 3. Manifest

```json
{
  "format_version": 1,
  "generator": {"product": "plane", "version": "1.5.0"},
  "source": {"workspace_id": "uuid", "workspace_slug": "acme", "workspace_name": "Acme", "exported_at": "datetime"},
  "entities": [
    {"name": "work_items", "count": 100000,
     "files": [{"path": "data/work_items/00001.jsonl", "records": 20000, "sha256": "hex"}]}
  ],
  "assets": [
    {"ref": "32-hex", "record_id": "uuid", "size": 1234, "sha256": "hex",
     "content_type": "image/png", "original_name": "diagram.png", "file_missing": false}
  ],
  "transforms": [],
  "helpers": []
}
```

Rules:

- Strict schema: unknown top-level or nested keys → `invalid_manifest`.
- `format_version` greater than the importer's current version, or lower than its minimum supported version → `unsupported_version` with a message naming both versions. Older supported versions are upgraded by importer-side steps before validation.
- Every `entities[].files[].path` and every `assets[].ref` with `file_missing: false` must exist in the container with the stated size and SHA-256; otherwise the import is rejected. Container entries not listed in the manifest are ignored. The digests are for diagnostics and defence in depth; authenticity comes from the envelope.
- `original_name` and any source storage path are descriptive only. Imported files are written to locations the importer chooses under the target workspace (FR-038).
- `source.*` is descriptive only. The target workspace is always the one chosen by the importing admin.
- Exports produced by the platform always write `"transforms": []` and `"helpers": []`. Their syntax is in [transform-dsl.md](./transform-dsl.md).

## 4. Entity files

One JSON object per line. Every record has `"id"` (UUID) and only the fields listed for its entity in the registry; unknown fields → `invalid_record`. References to other records are by `id`; references to people are by the `ref` of a `members` record.

| Entity (`name`) | Source model | Parent that must be live |
|---|---|---|
| `workspace` | Workspace (one record) | — (root) |
| `members` | WorkspaceMember + User (email, display name, role only) | workspace |
| `roles` | reserved — always empty in version 1 | — |
| `projects` | Project | workspace |
| `project_members` | ProjectMember (person ref + role) | project |
| `states`, `labels`, `estimates`, `estimate_points`, `work_item_types` | State, Label, Estimate, EstimatePoint, IssueType | project (or workspace for workspace-level labels) |
| `cycles`, `modules` | Cycle, Module | project |
| `work_items` | Issue (including archived items) | project, parent work item if any |
| `work_item_assignees`, `work_item_labels`, `work_item_links`, `work_item_relations`, `cycle_work_items`, `module_work_items` | IssueAssignee, IssueLabel, IssueLink, IssueRelation, CycleIssue, ModuleIssue | work item and the other side of the relation |
| `comments` | IssueComment | work item, project |
| `pages`, `project_pages`, `page_labels` | Page, ProjectPage, PageLabel | page, project |
| `assets` | FileAsset (uploaded only) | the record it is attached to (work item, comment, page, project) and that record's parents |

Rules applied by the exporter:

- Records with a deletion marker, and records whose parent chain contains a deleted record, are never written (FR-003).
- No credential, token, password material or key appears in any field (FR-004).

Rules applied by the importer, regardless of what the archive says:

- A record carrying a non-null `deleted_at` (or any unknown field) is never restored: deletion markers cause the record and its descendants to be skipped and counted (FR-032); unknown fields reject the import (FR-031).
- Workspace and project ownership are assigned from the target. A `workspace_id`/`project_id` value that disagrees with the record's position in the archive rejects the import.
- Rich-text fields are sanitised with the product's sanitiser; references to assets and people inside them are rewritten or neutralised.
