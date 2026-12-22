# Contract: Job Bundle Format v1

Covers FR-001, FR-004–FR-007, FR-014. Data types: [data-model.md](../data-model.md). Rationale: research R-03–R-07.

## Container

- ZIP (deflate or stored), file extension `.jbundle`, media type `application/vnd.jenkins.bundle+zip`.
- Entry names are UTF-8. Readers never use entry names as filesystem paths.

```text
items/<path>/config.xml        one per manifest item, <path> = ManifestItem.path (e.g. ios-nightly, mobile/ios-nightly)
manifest.json                  BundleManifest (UTF-8 JSON)
secrets-header.json            SecretsHeader
secrets.json.enc               ciphertext ‖ 16-byte GCM tag   (absent when scheme = none)
integrity.json                 written last
```

No other entries are allowed. Writers emit items first (streaming), then manifest, secrets, integrity.

## Item configuration

- The item's `config.xml` as stored on the source, except secret values (R-05):
  - included secret → text `{jenkins-bundle-secret:<sid>}`
  - omitted secret (exporter lacks Item/Configure) → text `{jenkins-bundle-secret-omitted:<sid>}`
- `<sid>` = `s` + decimal counter unique in the bundle.
- Readers reject any placeholder whose `sid` is not declared in `manifest.items[].secretIds` / `manifest.omittedSecrets`.
- Folder entries contain only the folder's own `config.xml` (children are separate items).
- Not carried: builds, `nextBuildNumber`, workspaces, artifacts, credential stores.

## manifest.json (example)

```json
{
  "formatVersion": 1,
  "rootPath": "mobile",
  "source": {"rootUrl": "https://prod-ci.example/", "identityFingerprint": "3f:a1:…", "jenkinsVersion": "2.6xx"},
  "exportedBy": "dana",
  "exportedAt": "2026-12-13T09:12:44Z",
  "items": [
    {"path": "mobile", "kind": "FOLDER", "type": "com.cloudbees.hudson.plugins.folder.Folder", "sha256": "…", "secretIds": []},
    {"path": "mobile/ios-nightly", "kind": "JOB", "type": "hudson.model.FreeStyleProject", "sha256": "…", "secretIds": ["s1", "s2"]}
  ],
  "plugins": [{"name": "git", "version": "5.7.0"}],
  "omittedSecrets": [],
  "secretCount": 2
}
```

## secrets-header.json and secrets.json.enc

Plaintext of `secrets.json.enc` is `{"s1": "value", "s2": "value"}` (UTF-8 JSON).

| scheme | Key | AAD |
|--------|-----|-----|
| `pbkdf2-sha256+aes-256-gcm` | PBKDF2-HMAC-SHA256(passphrase UTF-8, salt 16 B, iterations ≥ 600000, 512 bits) → bytes 0–31 AES key, 32–63 HMAC key | SHA-256 of `manifest.json` bytes |
| `rsa-oaep-sha256+aes-256-gcm` | random 256-bit AES key, wrapped with RSA-OAEP (SHA-256/MGF1-SHA-256) for `recipientFingerprint` | SHA-256 of `manifest.json` bytes |
| `none` | — | — |

Wrong passphrase ⇒ HMAC check (below) fails first ⇒ message "passphrase does not match this bundle", nothing staged.

## integrity.json

```json
{
  "algorithm": "HMAC-SHA256",            // or "SHA256withRSA"
  "signerFingerprint": null,             // source fingerprint for SHA256withRSA
  "entries": {"items/mobile/config.xml": "<sha256 hex>", "manifest.json": "…", "secrets-header.json": "…", "secrets.json.enc": "…"},
  "mac": "<base64>"                      // over canonical JSON of "entries" (keys sorted, no whitespace)
}
```

Verification order on import: size/entry limits → entry names vs manifest → per-entry SHA-256 → MAC/signature →
decrypt secrets → placeholder check → name validation → stage. Any failure ⇒ reject whole bundle with one of the
messages: `tooLarge`, `tooManyEntries`, `unsafeEntry`, `invalidItemName`, `tampered`, `wrongPassphrase`,
`notAddressedToThisController`, `unsupportedFormatVersion`.

## Compatibility

`formatVersion` is incremented only for incompatible changes; readers reject higher versions with a clear message.
Unknown JSON fields are ignored.
