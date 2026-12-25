# Portable .plane format, version 1

One file contains a bounded envelope header followed by an authenticated encrypted stream. For interoperability, fix the prefix to ASCII `PLANE1` followed by an unsigned four-byte big-endian JSON header length, then that many UTF-8 header bytes (maximum 64 KiB). Reject unknown major versions and duplicate JSON keys. Header fields identify format version, archive UUID, source deployment and workspace UUIDs, workspace data-key version and the two KMS-wrapped copies of that same workspace data keyset (workspace and platform recovery). Wrapped binary values use base64. Key references are opaque identifiers resolved only against local trust configuration. The envelope contains no plaintext key material.

Use the standard Tink Streaming AEAD ciphertext format with the AES128_GCM_HKDF_1MB template and pass the exact prefix, length and header bytes as associated data. Integrate the maintained library through a pinned backend dependency. Compress the payload before encryption using a gzip-compressed POSIX tar stream. Fully consume and authenticate the stream before making any result visible. [Tink streaming AEAD documentation](https://developers.google.com/tink/streaming-aead)

| Required content | Contract |
| --- | --- |
| `manifest.json` | UTF-8 JSON with schema version, archive and source identities, creation time, SHA-256 of exact envelope prefix/length/header, ordered entity descriptors (schema, member name, row count, byte length, SHA-256, dependency types), identity and grant schemas, asset inventory, transform sequence, helper definitions and declared fields. |
| `manifest.sig` | Source signing-key ID and base64 Ed25519 signature over the exact stored manifest bytes. Resolve the signer via the participating deployment trust registry, verify provenance and check all duplicated header identities before accepting the inventory. |
| `entities/{type}.ndjson` | One UTF-8 JSON object per LF-terminated line in source primary-key order. Empty entity files have zero bytes. Hash exact uncompressed bytes including line endings before decoding and applying transforms. Entity types and reference fields come from the destination's versioned registry. |
| `assets/{asset_uuid}` | One regular member per inventoried asset. Descriptor binds archive member, asset ID, parent, byte length and SHA-256. Original display name is metadata. Generate all storage keys in the target allocation. |

The reader accepts only the exact inventoried regular members plus manifest and signature. Reject surplus, missing, duplicate, absolute, aliased or traversal paths, links and special entries. Enforce configured admission limits on streamed and expanded bytes, member count and duration; abort failed jobs without publishing bytes. Verify both per-member digest and inventory counts. Check dependency closure, tenant ownership, live flags and live parent chains. Resolve typed references, including references embedded in supported serialized page content. Never treat an identity claim as a local account or delegate grants through archive directives. A successful cross-instance round-trip requires compatible schema profiles, trusted source signer and explicit source decryption authority; a support recovery attempt additionally needs documented source-customer approval.

## Transform vocabulary

Use a versioned ordered JSON array of typed operation objects. Each names a registry-approved entity and declared input/output fields. Validate the entire program (including unused helper definitions) against the local read/write schema before running it. Any operation targeting identities, membership controls, target scope, asset paths or reserved ID mapping fields is invalid. Only the restore engine writes those fields.

| Operation | Inputs and result |
| --- | --- |
| `enum_map` | Map a declared field through an explicit finite literal table. Fail on unmapped values. |
| `rename` | Move a declared source value to a permitted target field. Reject incompatible types or overwrite conflicts. |
| `numeric_order` | Assign stable ascending or descending ranks for a declared numeric field within a declared entity stream, with source ID as tie breaker. Restrict to top-level transforms over the declared stream. |
| `format` | Substitute declared scalar fields into literal templates using named placeholders only. |
| `lookup` | Traverse a finite declared field path within the supplied record. Reject undeclared, missing or type-incompatible segments. |
| `call` | Invoke a typed named helper with literal/declared record arguments. Built-ins implement slug generation, job-frozen UTC time and persisted UUID allocation scoped to job, record and instruction. |

Manifest-defined helpers declare arguments, return type and a sequence of record-local operations; calls form an acyclic graph. For each record cap the total at 100 operations after expanding all calls. Restrict formatting to substitution and forbid expressions, arbitrary attributes, external lookups, clock or filesystem access. Reject unknown names, missing fields, invalid signatures and type errors before publication. Record the selected version and deterministic job inputs for replay. Schema conformance tests should include cross-instance golden bundles, all six operations, nested helpers, limit boundaries, authentication and digest failures, and forbidden writes.
