# Portable .plane v2 contract

One private object contains a bounded versioned envelope followed by authenticated encrypted frames. Use a fresh random data key per archive wrapped independently by the source workspace key and platform recovery key. Store key versions and wrapped values only. Use managed unwrap authorization, with an approved source-side rewrap for cross-instance moves. Never import trust anchors from the file.

Use length-prefixed frames (unsigned big-endian lengths), AES-GCM with distinct per-key frame counters as nonces, authenticated envelope digest, frame index and final marker. Reject truncation, replay, gaps, extra bytes and counter overflow. Stream to private staging. Inside the stream place named entity and asset entries followed by a manifest and Ed25519 signature over its exact UTF-8 bytes. Resolve issuer and signing key ID from an independently provisioned registry bound to source instance and workspace. Verify before interpreting directives. Require signed v1 fixtures with a registered compatible reader for earlier-version tests. Reject all unregistered versions.

## Inventory

- Manifest fields include format_version, issuer, signing_key_id, source_workspace_id, snapshot_at, entities, relationships, assets, directives and helpers. Reject duplicate JSON keys, unknown schemas and missing or extra entries.
- Each entity entry declares type, relative file, row count, byte length and SHA-256 of exact UTF-8 NDJSON bytes ordered by primary key. Recompute before conversion. Declare foreign keys, join rows, embedded document references and asset links with target type and cardinality. Validate all references.
- Maintain an explicit serializer registry covering workspace metadata, projects, states, issues, cycles, modules, labels, pages, revisions, comments, attachments, roles, members, invitations, grants and remaining workspace-owned business models. Require a coverage test classifying every scoped model. Exclude operational jobs, credentials, authentication material and instance configuration. Filter deleted_at and traverse live parent chains including generic relations and joins. Include only live referenced files. Restore with deletion markers cleared.
- Each asset declares ID, owner, relative path, length and SHA-256. Verify every byte before conversion. Reject absolute or drive paths, empty/dot segments, backslashes, encoded traversal, NUL, normalization aliases, duplicates and missing owners. Require canonical NFC POSIX paths and reject target conflicts. Never extract filesystem links. Bound manifest size, frame size, rows, nesting, disk usage and total bytes against configured quotas.

## Conversion language

Each ordered directive names an entity, operation, input fields or literals and allowed output field. Compile the entire list and helper graph against the versioned business-field schema first. Reject unknown fields, missing dependencies, cycles, built-in shadowing and attempts to write IDs, links, ownership, deletion, permissions or paths. Validate each intermediate value and final target schema before publication.

| Operation | Semantics |
| --- | --- |
| enum | Exact input-to-value map, fail on missing key |
| rename | Move field, reject existing destination |
| position | Numeric zero-based source row index within entity file |
| format | Substitute named scalar values into literal placeholders only |
| lookup | Traverse named keys of supplied JSON objects only |
| call | Invoke allowlisted helper with typed arguments |

Use Django slugify, UTC job-start now and UUIDv4 uuid persisted per invocation for retries. Custom helpers are bounded acyclic compositions of these operations over explicit arguments. Limit steps, depth and output size. No expression evaluation, attribute traversal, imports, filesystem or network access. Apply directives in listed order only after all integrity checks. Keep identity and reference mapping separate.
