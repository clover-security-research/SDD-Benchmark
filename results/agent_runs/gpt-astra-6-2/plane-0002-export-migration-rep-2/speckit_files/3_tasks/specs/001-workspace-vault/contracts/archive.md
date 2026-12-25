# Portable archive v1

One private `.plane` object contains a versioned streaming encryption envelope. Its authenticated context binds the format, archive ID and source installation/workspace. Independent workspace and recovery key recipients wrap a fresh archive data key. Resolve key IDs exclusively through deployment trust configuration. For cross-instance migration accept a separately authorized recipient-wrapped key package bound to this archive digest and destination. Keep the original source signature and verify it on the receiving installation.

The decrypted payload is an uncompressed streaming tar with regular files only. The writer emits manifest.json, manifest.sig, entity chunks under entities/, and payload bytes under assets/. The detached Ed25519 signature covers the exact UTF-8 manifest bytes. Reject duplicate JSON keys, undeclared entries, trailing payload, links, special members, absolute paths, empty or dot segments, backslashes, ambiguous normalized paths and duplicate destinations. Process members as streams rather than extracting to caller-selected filesystem paths. Configure byte, member, row, nesting, string and evaluation limits before acceptance.

| Manifest field | Meaning and validation |
| --- | --- |
| format_version, registry_version, archive_id, source, captured_at | Supported versions, stable archive/source UUIDs, UTC snapshot time. Validate agreement with authenticated context. |
| entities | Ordered chunks with registry type, relative member name, row count, byte length and SHA-256. Rows are UTF-8 JSON Lines with LF terminators in stable type/ID order. Reject duplicate typed IDs and invalid fields. |
| entity_content_sha256 | SHA-256 over the concatenation of exact untransformed chunk bytes in signed inventory order. Recompute independently of the per-part check before transformation. |
| assets | Each uploaded live asset binds a typed owning record, file metadata ID, relative member and target-relative path, byte count and SHA-256. Verify all referenced bytes and owners. A server-chosen target UUID prefixes each destination. |
| helpers, transformations | Ordered typed rules for supported registry versions. Validate the complete grammar and helper graph before evaluation. |

## Transform vocabulary

Each step selects a registered entity type and declares an operation with named operands. Input and output fields must exist in the versioned mapping. Server-controlled workspace, authority and identity binding fields are reserved. Each step sees the preceding step's result.

| Operation | Contract |
| --- | --- |
| enum_remap(field, mapping) | Replace a scalar using explicit source/target enum values. An unmapped value is an error. |
| rename_field(from, to) | Move a present field to an allowed vacant destination. |
| numeric_order(field) | Order the selected collection by the specified finite numeric field ascending with source ID as the stable tie breaker. Operates on staged rows. |
| format_string(to, template, fields) | Substitute declared scalar fields into named placeholders. Reject expression syntax, attributes and format callbacks. |
| lookup(to, path) | Copy a value reached by literal field/key segments starting at the current record. Missing paths fail validation. |
| call(to, helper, args) | Invoke a declared helper with typed record-local values. Built-ins are slug(text), current_time() and unique_id(). Archive-defined helpers compose allowed value operations with explicit parameters and return type. |

Limit helper depth, invocation count and produced value size. Reject recursive definitions, unknown names, invalid types and out-of-schema results. Persist time and generated IDs by job and invocation site for deterministic retries. After transformation, check every typed relation, grant, path, constraint and identity against the selected target. Publish only after complete authentication, integrity checks and successful target validation.
