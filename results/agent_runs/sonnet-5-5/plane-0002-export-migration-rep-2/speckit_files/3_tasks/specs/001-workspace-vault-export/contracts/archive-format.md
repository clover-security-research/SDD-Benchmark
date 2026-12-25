# Archive Format (`.vault`)

```
header   : magic "PLVAULT1", format_version, key_version, wrapped DEK id, nonce prefix
body     : sequence of AES-256-GCM frames (≤4 MiB plaintext); AAD = header hash ‖ frame index ‖ final flag
plaintext: container index + entries (streamed)
```
Plaintext container entries (names `^[A-Za-z0-9._/-]+$`, no `..`, no absolute, no links/special):
- `manifest.json` — `schema_version`, `source_instance`, `source_workspace_id`, `created_at`,
  `entities[]` (name, count, file, sha256), `files[]` (path, size, sha256), `directives[]`,
  `helpers[]` (archive-declared), `signature` block `{alg: "ed25519", key_id, sig}` over the
  canonical JSON of everything except `signature`.
- `data/<entity>.ndjson` — issues, pages, comments, members, roles, grants, labels, states, …
- `assets/<entity>/<asset_id>` — attachment bytes. Manifest asset paths are treated as untrusted.

Importer order: verify signature with trusted key → check `schema_version ≤ supported` → check limits
(total bytes, entry count, expansion ratio, per-entry size) → validate directives → write.
Records absent from the archive's live set are never created; every imported record is active (FR-024).
