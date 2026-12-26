# Proposed .jbundle v1

Stream a UTF-8 ZIP with manifest.json, items/000001/config.xml and subsequent numbered entries, plus optional secrets/000001.bin entries. Never extract using supplied paths. Manifest may come last. Example of one redacted job follows.

```json
{"version":1,"root":"https://dev.example/","fingerprint":"sha256:…","exporter":"lead","exportedAt":"2026-12-25T12:00:00Z","plugins":{"git":"5.0"},"items":[{"path":"batch","type":"hudson.model.FreeStyleProject","entry":"items/000001/config.xml","sha256":"…","slots":[{"id":"s1","state":"omitted"}]}]}
```

Use full descriptor IDs and slash-separated relative paths including selected names. Collapse ancestor/child selections before mapping. Require explicit folder parents within each subtree. Reject unsupported versions, duplicate JSON keys, duplicate or unlisted entries, links, absolute paths, backslashes, empty or dot segments, target-normalized collisions, digest mismatches, DTDs and external entities. Count actual compressed input and aggregate expanded bytes separately against the configured limit (default 200,000,000 bytes), including metadata. Limit entry counts and XML depth before allocation.

Read each visible item with ExtendedRead and prune denied branches. Retain all registered configuration redactions. Remove credential stores and local policy. Preserve credential IDs. Replace secret nodes with reserved slot markers tied to provider field locations. Omitted slots require an unambiguous existing value or explicit replacement before apply. Never interpret arbitrary XML text as a secret instruction.

For protected slots include manifest protection mode and slot entry names. Use a random 256-bit content key. Offline wrap it using AES-256-GCM with PBKDF2-HMAC-SHA256 (600000 iterations, random 16-byte salt, UTF-8 passphrase). Linked mode wraps only to the pinned target via RSA-OAEP with SHA-256 and MGF1-SHA256. Encode salt, wrapped key and wrap nonce in standard Base64. Each slot file holds a fresh 12-byte nonce, AES-GCM ciphertext of UTF-8 value and 16-byte tag. Use distinct nonces and authenticate exact manifest bytes plus NUL plus slot ID as associated data. Bind offline key wrap to UTF-8 jbundle-v1. Verify all tags before accepting preview. Plain digests alone provide no source authentication. Restore via target Secret serialization. Inspection lists metadata and masked XML without decrypting values.
