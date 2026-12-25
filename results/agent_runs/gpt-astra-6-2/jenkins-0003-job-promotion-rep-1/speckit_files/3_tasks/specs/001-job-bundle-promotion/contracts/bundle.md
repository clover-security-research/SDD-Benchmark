# Job bundle format v1

A `.jbundle` is a ZIP with UTF-8 member names. A standard ZIP reader can list it and read the manifest and redacted XML. Archive paths use forward slashes. Selecting `games/arcade` includes `items/arcade/config.xml` and, for example, `items/arcade/racer/config.xml`. Import under `sandbox` maps these to `sandbox/arcade` and `sandbox/arcade/racer`. Every selected folder has its own item record and XML.

| Member | Content |
|---|---|
| `manifest.json` | UTF-8 JSON object with integer `version` (1), `sourceRootUrl`, `sourceFingerprint`, `sourcePublicKey` (base64 DER SubjectPublicKeyInfo), `exporter` (account ID), `exportedAt` (UTC RFC 3339), `items`, `plugins`, `members`, and `envelope`. |
| `items/<relativePath>/config.xml` | Readable, sanitized Jenkins item XML. The corresponding item record contains `path`, `type` (descriptor ID), and `fields`. Each field identifies its adapter, stable logical field key, and disposition (`included` or `omitted`). Adapters locate fields structurally, including named password parameters, independently of ordering. |
| `secrets.bin` | Optional authenticated ciphertext. Plaintext is a UTF-8 JSON array of records with string `path`, `adapter`, `key`, and `value`. Exactly one record per included field. |
| `manifest.sig` | Binary RSASSA-PKCS1-v1_5 SHA-256 signature from the source controller identity over the exact stored manifest bytes. |

`plugins` maps referenced plugin short names to their source versions. `members` maps each XML member and optional ciphertext member to its lowercase hex SHA-256 digest of uncompressed bytes. Fingerprints are lowercase hex SHA-256 over DER SubjectPublicKeyInfo. Verify all digests, signature and fingerprint before interpreting XML. An uploaded self-described key supports integrity checks. Display its identity for out-of-band comparison. Linked operations additionally require the accepted fingerprint. Source identity material must be available at export.

## Protected fields

Authorize traversal and ExtendedRead for each included item using the exporting identity or bounded delegation. Route XML through Jenkins' configuration redaction extensions. For all callers, strip recoverable source ciphertext from readable XML, retain safe field placeholders and exclude credential stores and local policy records. A typed adapter can export an embedded value only with explicit disclosure rights for that item and recipient. Treat opaque plugin redactions conservatively. If a redaction cannot be safely located and merged, block the affected write with a field warning. Never infer protected-field semantics from a literal mask typed by a user. Credential IDs are ordinary references and may elicit a destination-context warning.

An omitted field preserves the existing destination value under the same stable field key. A required missing value blocks create. Included values are decoded only after authorization and authenticated decryption, then stored with the target's normal secret serializer. Diff text uses •••• for both values and reports the change separately.

## Envelope profiles

Use standard JCA algorithms. Base64 fields use RFC 4648 standard alphabet with padding. For `mode=none`, omit the sidecar. Otherwise use a fresh 12-byte random IV (base64 `iv`), AES-256-GCM, 128-bit tag appended to ciphertext, and UTF-8 associated data `jenkins-job-bundle-v1`. Use a fresh key or salt for each export. The signed manifest binds the sidecar to the exact configuration, field dispositions and source.

- `mode=passphrase` uses PBKDF2-HMAC-SHA256, 600,000 iterations, a fresh random 16-byte base64 `salt`, and a 32-byte derived key. Password input is UTF-8, with no normalization or terminating newline. Accept interactive hidden input, a protected file descriptor, or a multipart body over TLS. Exclude it from URLs, process arguments, diagnostics and persistence.
- `mode=recipient` uses a random 32-byte AES key wrapped to the accepted target RSA public key using RSA-OAEP with SHA-256, MGF1-SHA256 and an empty label. Store base64 `wrappedKey` and `recipientFingerprint`; require an exact local identity match and an accepted source grant. Pin parameters explicitly in JCA.

## Reader requirements

Stream into a private bounded staging area. Enforce the configured limit (default 200 MB) against both received and total expanded bytes. Bound member count, metadata, depth and parsing resources. Reject unsupported versions, duplicate JSON keys, malformed field maps, unexpected or duplicate members, symbolic links, absolute or ambiguous paths (including backslashes, drive prefixes, empty segments and dot segments), and collisions under target naming rules. Verify item descriptor compatibility and confinement beneath the destination using Jenkins naming and item-group APIs. Disable external XML entities and DTDs. Clean up partial staging after failures. Wrong passphrases and damaged ciphertext produce an unlock failure before any item write.

For interoperability, check independently generated archives using fixed UTF-8 passphrases including non-ASCII characters, salt, IV and expected derived key/ciphertext. Exercise both Java and an independent standard library reader against the same fixture. Production exports always use fresh randomness.
