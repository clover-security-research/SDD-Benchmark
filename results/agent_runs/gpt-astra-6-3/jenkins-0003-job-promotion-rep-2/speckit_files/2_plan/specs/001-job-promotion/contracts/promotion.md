# Promotion interfaces v1

All proposed paths are relative to the Jenkins context. Use normal Jenkins authentication and crumb rules for browser POSTs. Scripts use API tokens. Bind preview IDs to principal, destination and revision. Reauthorize every operation. Return JSON with status, operation ID, visible rows, warnings and applicable preview, request or batch ID. Use 200 for success, 202 pending, 400 invalid input, 403 denied, 404 undiscoverable, 409 stale or conflicting, 410 expired, 413 oversized and 502 unavailable peer. Errors include safe corrective advice.

## User and automation routes

Under the root or item URL append `promotion/`. Hide unavailable actions and repeat checks server-side.

| Method and suffix | Input and result |
|---|---|
| POST export | Job or folder, optional passphrase via protected body. Return .jbundle. Require ExtendedRead per item, prune inaccessible branches, announce redactions before download. |
| POST inspect or import | Multipart bundle, passphrase where needed, destination from URL. Inspect only displays sanitized contents. Import defaults to preview. |
| GET tree / POST pull | Named active folder source and relative parent for browsing or selected paths for pull. Return names and types or preview. Require destination Create. |
| POST apply | Preview ID and revision plus explicit confirmation. Scripted import and pull may instead send apply=true in the initial call. Protected results always become pending. |
| GET requests or requests/{id} | Own or reviewable requests only. Return filtered details. |
| POST requests/{id}/refresh or requests/{id}/approve | Expected revision. Return revised preview or claimed application outcome. |
| GET history | Item Read. Filter cross-item evidence including manifest and diffs. |
| POST sources/save, sources/test or protection | Folder Configure. Name and URL or boolean protection. Show source and target fingerprints. Repeat discovery on test. |
| POST handoff | Authorized source selection and active destination. Return target navigation with short-lived single-use opaque reference. |

Require Administer at root, otherwise Create at receiving parents including descriptor and manual naming checks, Configure for changed existing items and equivalent permissions in proposed nested parents. Deny unverifiable permissions. Allow readers to submit protected proposals only. Require reviewer Configure on every governing protected folder and all execution rights. Show target XML only with ExtendedRead, always masked. Report missing or older plugins, unresolved credential IDs and unmatched label expressions without revealing inaccessible target inventory. Block unloadable configs.

## Archive

ZIP entries are manifest.json and one UTF-8 XML file at `<selected-name>/<optional-descendants>/config.xml` per item. Manifest v1 carries version, sourceRoot, fingerprint, exporter, exportedAt, plugins (ID and version), items (relative path, descriptor ID, SHA-256 digest, secret slots and omissions), and encryption envelope. Reject unknown versions, undeclared entries, traversal, absolute names, links, ambiguous separators, overlapping roots, duplicate normalized or filesystem-equivalent names, missing parents and invalid Jenkins names. Bound both incoming and expanded bytes, entry counts and XML depth while streaming.

Use a random AES-256-GCM content key, unique 96-bit nonce per field, binding path, descriptor and slot as authenticated data. Authenticate the manifest and entry digests with a separate nonce and tag over canonical metadata excluding that tag. Wrap the key with AES-GCM using PBKDF2-HMAC-SHA256 (600000 iterations, random 16-byte salt) for passwords or RSA-OAEP with SHA-256 and MGF1-SHA256 for the pinned target. Record mode, parameters, wrapped key, nonces and tags in base64. Reject failed authentication before loading. Redacted-only archives may use digest-only integrity and carry no recoverable secrets. Treat upload provenance as asserted. Preserve omitted target fields by stable slot or block ambiguous or required missing values. Re-encrypt restored fields locally. Never include credential stores or print secret material.

## Controller protocol

Admin-only Trusted controllers accepts verified target key, scope and destination after independent fingerprint comparison. Discover via instance-identity/ and signed nonce challenge. For invalid pages show status and at most 2048 bytes of escaped allowlisted diagnostic text after redaction. Suppress unsafe bodies.

Root `promotion/peer/{challenge,tree,pull,handoff}` POSTs use scoped controller authentication independent of browser sessions. Sign canonical UTF-8 JSON with SHA256withRSA covering method, route, sender, recipient, destination, full selection, body digest, UTC time and nonce. Reject replay, skew over five minutes, invalid signatures, changed scope or keys. Sign responses binding request nonce and result digest. Stream target-encrypted pulls. Handoff stores selection only, requires normal target login and authorization, then opens preview without submitting or applying.

## CLI and audit

Register `promotion-export ITEM`, `promotion-import DEST [--apply]`, `promotion-inspect`, `promotion-requests DEST` and `promotion-approve DEST ID REVISION`. Use stdin for incoming ZIP, stdout for export bytes or structured results, stderr for safe errors and nonzero exit on failure. Supply passphrases through a protected client input stream with optional length-prefixed framing, never arguments. Publish a PromotionListener extension receiving committed sanitized batch evidence and stable event IDs for deduplication.
