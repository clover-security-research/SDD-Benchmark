# Vault bundle and outbound transfer contract

## Contents of a version 1 bundle

A published `.plane` file is one immutable encrypted object. Use a maintained streaming authenticated-encryption library, with an archive-specific data key in the source workspace's key domain. A bounded envelope carries the format version, source instance, workspace and archive IDs, source signing-key ID, and two independently recoverable wraps of the same data key. Bind these identifiers and wraps to the authenticated payload. Verify the trusted source signature covering the envelope and encrypted payload using the instance trust store. Key IDs select preconfigured providers. Key material and trust anchors never come from user-supplied URLs. Support recovery requires an authorized operator and a durable audit entry recording the reason before release to the restore service. For cross-instance transfer the trusted broker rewraps for the authorized target service, scoped to this archive and target. Operators receive only the transfer reference.

The plaintext is a ZIP64 container with DEFLATE compression and three entry families.

| Entry | Required content |
| --- | --- |
| `manifest.json` | Format and entity-schema versions, source workspace and archive IDs matching the envelope, ordered entity inventory, entity digest, asset inventory, ordered directives and named helper definitions. |
| `entities/<type>/<part>.ndjson` | Typed records with source IDs, declared fields and typed references. Inventory entries specify type, part path, record count, exact uncompressed byte count and SHA-256 digest. |
| `assets/<asset-id>` | Raw attachment bytes. Inventory entries declare source asset ID, owner references, path, byte length and SHA-256 digest. Display names are metadata only. |

Write UTF-8 JSON records as compact sorted-key objects, one LF after each record. Order records by source identifier within a type and retain that order across parts. Compute the entity SHA-256 incrementally over the concatenated **exact uncompressed NDJSON bytes** in manifest inventory order. Verify all counts, component digests, the aggregate digest and the final authenticated stream marker before interpreting directives. The empty entity stream hashes the empty byte sequence.

The versioned export registry defines ownership, field types, references and restore order for each supported model, including through tables, comments, pages, rich-text references and assets. Use a consistent database snapshot, apply each model's live predicate independently and follow exclusive ownership to a live parent. Discard links whose required endpoints are excluded. Stream immutable asset versions from storage, failing the export if bytes disappear or differ during copying. Commit archive availability only after the final object and complete inventory have been verified.

## Import reader

Spool to private job-scoped staging under configured byte, time, entry-count and expanded-size limits. Reject duplicate or undeclared entries, unsupported versions, non-regular entries, unsafe member names, invalid IDs, missing required references and mismatched integrity values. Read declared entries by exact logical name. Generate target storage keys from trusted target workspace and mapped IDs. Publish their DB associations only after all target bytes are durable. A failed attempt leaves staging inaccessible and recoverable by cleanup.

Compile directives against the versioned registry. Each has an entity type, declared input field paths, opcode, typed arguments and allowed output field. Enum mapping uses an explicit map, rename uses declared source and destination fields, numeric ordering takes a numeric key with a stable source-ID tie break, and formatting interpolates declared scalar arguments only. Lookup follows typed declared record links. Named calls resolve to slug generation, current UTC time, fresh IDs or archive-defined compositions of allowed operations. Check helper arity, types, field access and the complete acyclic call graph before evaluation. Limit each record to 100 expanded operations. Persist the job clock and generated identifier mappings across retries. Return the entry, type, record ID and directive index where applicable in a sanitized failure.

## Customer transfers and HTTPS restore

Use authenticated S3, S3-compatible, GCS or HTTPS delivery to one configured origin and location. Send the completed ciphertext with stable occurrence/object identity. Require a successful provider completion or HTTP success acknowledgement. Retry the same object key, or send a stable idempotency key to HTTPS receivers. Record delivery outcome separately from archive completion.

Validate the final origin, port and resolved addresses before each connection, including SDK retries, multipart and resumable requests. Require HTTPS with certificate and hostname verification and connect to a validated IP using the configured hostname for TLS. Reject loopback, link-local, metadata, reserved and private destinations, including equivalent IPv6 forms. Allow private storage only for a specific operator-approved self-managed endpoint and permitted private addresses. Permanent denials still apply. Bind write credentials to their configured origin, bucket and prefix. Decline redirects on authenticated uploads. Validate permitted read redirects at every hop, omit credentials across origins and bound their number. Apply identical transport policy to fetches before reading into private staging. Enforce one active fetch and five starts per rolling hour per target, plus streamed byte and elapsed-time caps. Log operation IDs and sanitized errors only.
