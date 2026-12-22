# Contract: Bundle Format v1

**Media type**: `application/vnd.jenkins.bundle+zip`. **Extension**: `.jenkins-bundle`. **Container**: ZIP (deflate or stored), UTF-8 entry names.

## Layout

```text
manifest.json                       # required, first entry
manifest.sig                        # required when secretsMode = IDENTITY or origin is a pull/hand-off; base64 SHA256withRSA
secrets.json                        # required iff any item has secretIds
items/<relPath>/config.xml          # one per ManifestItem; relPath "." for the export root itself
```

`relPath` is the item's path relative to the export root. It uses `/` separators, and every segment is a valid Jenkins item name. Exporting folder `mobile` produces `items/./config.xml` for `mobile` itself and `items/ios-nightly/config.xml`, `items/team/a/config.xml`, … for its descendants. On import into destination `D`, `.` maps to `D/<exportRoot short name>`, and other paths map to `D/<exportRoot short name>/<relPath>`.

## manifest.json

```json
{
  "formatVersion": "1.0",
  "bundleId": "8d1c…",
  "exportRoot": "mobile",
  "source": { "rootUrl": "https://dev-ci.example/", "fingerprint": "AB:CD:…" },
  "exportedBy": "alice",
  "exportedAt": "2026-12-13T10:00:00Z",
  "secretsMode": "PASSPHRASE",
  "recipientFingerprint": null,
  "omittedCount": 0,
  "plugins": [ { "name": "workflow-job", "version": "1520.v56d65e3b_4566" } ],
  "items": [
    { "path": ".", "type": "FOLDER", "descriptorId": "com.cloudbees.hudson.plugins.folder.Folder",
      "secretsRedacted": false, "secretIds": [], "configSha256": "…" },
    { "path": "ios-nightly", "type": "JOB", "descriptorId": "org.jenkinsci.plugins.workflow.job.WorkflowJob",
      "secretsRedacted": false, "secretIds": ["s1"], "configSha256": "…" }
  ]
}
```

Readers reject:
- an unknown major `formatVersion`;
- unknown top-level fields, but only when the major version is the same and the field is listed as required in a later minor version (otherwise unknown fields are ignored);
- item entries not listed in the manifest, and listed items with no entry;
- a parent listed after its child;
- a `configSha256` mismatch.

## Secret placeholders in config.xml

Exported secrets appear as the text node `{{jenkins-bundle-secret:<id>}}`, where `<id>` matches `[a-z0-9]{1,16}` and is unique within the bundle. Redacted secrets (exporter lacked Item/Configure) appear as `********`, exactly as in the read-only `config.xml` view.

## secrets.json

```json
{
  "mode": "PASSPHRASE",
  "kdf": { "alg": "PBKDF2WithHmacSHA256", "iterations": 600000, "salt": "<b64 16B>" },
  "wrappedKey": null,
  "cipher": { "alg": "AES-256-GCM", "nonce": "<b64 12B>", "tagBits": 128 },
  "aad": "sha256(manifest.json)",
  "ciphertext": "<b64>"
}
```

- `mode: IDENTITY`: `kdf` is null, and `wrappedKey` is the base64 RSA/ECB/OAEPWithSHA-256AndMGF1Padding encryption of the 32-byte AES key under the recipient's identity public key.
- The plaintext is a UTF-8 JSON object of the form `{ "<id>": "<secret value>" }`.
- The AAD is the raw 32-byte SHA-256 of the exact `manifest.json` bytes.

## manifest.sig

`base64( SHA256withRSA( sha256(manifest.json bytes) ) )`, signed with the source controller's instance-identity private key. Verifiers use the public key pinned for the `source.fingerprint`, never a key carried inside the bundle.

## Limits (enforced on read)

| Limit | Default |
|---|---|
| Compressed bundle size | `maxBundleSizeMb` (200 MB) |
| Total uncompressed size | 4 × compressed limit |
| Entries | 10,000 |
| Single `config.xml` | 10 MB |
| Per-entry compression ratio | 100:1 |
| Path | no `..`, no absolute paths, no `\`, no NUL, no symlink mode bits, no duplicates |

## Compatibility

The format is versioned. A minor version adds only optional fields. Tools can inspect a bundle with `unzip` + `jq`. Secret values require the passphrase or the recipient's private key.
