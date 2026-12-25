# Contract: Vault Archive Format (schema_version 1)

## Container
A sequence of length-prefixed entries, read one by one (no tar/zip auto-extraction). Entry names are relative, `/`-separated, and must start with `data/` or `assets/` (or be exactly `manifest.json`).

Rejected: absolute paths, `..`, backslash, NUL, symlinks and devices, duplicate names, and names over the length limit.

## Layout
```
manifest.json            # canonical JSON, plaintext header (no PII), signed
data/<entity>.ndjson.part-NNNN   # AES-256-GCM chunked, gzip inside
assets/<asset-uuid>      # AES-256-GCM chunked
```

## Manifest
- `schema_version`, `created_at`, `source_instance` (id plus Ed25519 public key fingerprint), `source_workspace` (id, slug, name).
- `parts`: `[{name, sha256, bytes, entity, records}]`, covering every data and asset file.
- `content_digest`: SHA-256 over the sorted `(name, sha256)` list.
- `encryption`: `{alg: "AES-256-GCM", chunk_bytes: 4194304, recipients: [{fingerprint, role, wrapped_dek}]}`. `wrapped_dek` is the DEK sealed with ephemeral X25519, HKDF-SHA256 and AES-GCM.
- `directives`: ordered list (below). `helpers`: map of declared helper → body.
- `signature`: Ed25519 over canonical JSON of everything above, with the signer fingerprint.

## Verification order (importer)
1. Authorize the caller against the target (before opening the archive).
2. Enforce size, file-count and entry-name rules while streaming the entry table.
3. Verify the signature against trusted keys, then every part hash and the digest. A mismatch rejects the archive and audits it.
4. Validate all directives and helpers in full.
5. Only then unwrap the DEK with caller-supplied key material, decrypt and import. GCM chunk failure aborts the import.

## Directives
Each is `{"op": <name>, ...}`. Anything else rejects the whole archive.

| op | fields | Constraint |
|---|---|---|
| `remap` | entity, field, map{old→new} | ≤ 1024 entries, scalar values |
| `rename` | entity, from, to | both are known fields |
| `order` | entity, field, expr | numbers, the record's numeric fields, `+ - * /` and parentheses; depth ≤ 8 |
| `template` | entity, field, template, args[] | positional `{0}`…`{n}` only, args are listed record fields, no `!` or `:` or `.` or `[]` |
| `lookup` | entity, field, path | path is a field name, or `<declared_relation>.<field>` within the archive |
| `call` | entity, field, helper, args[] | helper is built-in (`slugify`, `now`, `uuid`) or declared |

A helper is `{params[], steps[]}` and its steps use only the ops above. It has ≤ 32 steps and call depth ≤ 4, with no direct or mutual recursion. It has no I/O.

## Members and roles (data/members.ndjson)
`{email, email_verified_claim, role, custom_roles[]}`. The claim is **ignored**; the importer matches only against its own verified users. Role is capped at the importing admin's grantable maximum. Unknown permissions are dropped and reported.

## Versioning
`schema_version` greater than supported means refused with a clear message. Lower supported versions import through declared directives.
