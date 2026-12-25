# Contract: Bundle File Format (version 1)

Covers FR-001 to FR-007 and FR-005 (the structure must be documented so operations teams can inspect bundles with their own tools). Decisions behind it: [research.md](../research.md) R2–R4.

## Container

A ZIP archive (ZIP64 when larger than 4 GB, although the default maximum is 200 MB). Entry names use `/` and are relative. Entries not listed below make the bundle invalid.

```text
manifest.json
secrets/verifier.bin
secrets/<n>.bin                   n = 0, 1, 2, ...  (contiguous)
items/<path>/config.xml           one per item; <path> is the item's relative path
```

Rules:

- Entry names MUST NOT be absolute, MUST NOT contain `..` segments or backslashes, and MUST be unique (zip-slip protection).
- `items/<path>/config.xml` is present for every `items` entry in the manifest and for nothing else.
- A folder's own configuration is `items/<folder-path>/config.xml`; its children are separate entries under `items/<folder-path>/<child>/config.xml`.
- Total uncompressed size MUST NOT exceed the configured maximum (default 200 MB, FR-046). The importer counts bytes while reading and aborts at the limit, stating the limit in the error.

## manifest.json

```json
{
  "formatVersion": 1,
  "items": [
    { "path": "payments/settlement-batch", "type": "job" },
    { "path": "payments", "type": "folder" }
  ],
  "sourceAddress": "https://dev.example.org/",
  "sourceFingerprint": "SHA256:3f:a1:...",
  "exportedBy": "alice",
  "exportedAt": "2026-12-24T10:15:00Z",
  "pluginVersions": { "workflow-job": "1400.v1", "credentials": "1300.v2" },
  "encryption": {
    "mode": "passphrase",
    "kdf": { "algorithm": "PBKDF2WithHmacSHA256", "iterations": 600000, "salt": "base64..." },
    "cipher": "AES/GCM/NoPadding"
  }
}
```

- `encryption.mode` is `passphrase` for exports and uploads, or `pull` for bundles produced for a linked target. A `pull` manifest has `encryption.wrappedKey` (base64 RSA-OAEP-wrapped AES-256 key, see [controller-protocol.md](controller-protocol.md)) and no `kdf`.
- `pluginVersions` is taken from the `plugin="name@version"` attributes in the configurations (FR-002).
- Unknown keys MUST be ignored by readers of the same `formatVersion`.

## Secrets

- `secrets/verifier.bin`: encrypted with the derived key; plaintext is the 16-byte ASCII string `JenkinsBundle-v1` (exact bytes are fixed by this contract). Used to detect a wrong passphrase before any item is read (FR-011).
- `secrets/<n>.bin`: `nonce (12 bytes) || ciphertext || tag (16 bytes)`, AES-256-GCM, with a fresh random nonce per secret. No associated data.
- For `pull` bundles the same format is used with the content key unwrapped from `encryption.wrappedKey`.

## Items: placeholder syntax

A configuration element holding a secret has its encrypted value replaced by the placeholder:

```xml
<defaultValue>{bundle-secret:0}</defaultValue>
```

- The placeholder is the exact string `{bundle-secret:` + decimal index + `}`.
- Every index in an item MUST exist in `secrets/`. Unknown indices are an import error (the bundle is refused before any item changes).
- Configurations contain no plaintext secret values and no encrypted values in the controller's own format (the master key is never exported).

## Excluded content (FR-006, FR-007)

Not present in any bundle: build records, artifacts, workspaces, agents, clouds, global configuration, credential stores. Credentials referenced by ID appear only as the ID inside the configuration.

## Versioning

- `formatVersion` 1 is the only version defined by this contract.
- An importer MUST refuse a bundle with a higher `formatVersion` and state the supported version.
- A new minor field is added without a version change; readers ignore unknown keys.

## Example inspection

`bundle-inspect` (see [cli.md](cli.md)) and any ZIP tool can list entries; the manifest and item configurations are plain text. Only the `secrets/` entries require the passphrase.
