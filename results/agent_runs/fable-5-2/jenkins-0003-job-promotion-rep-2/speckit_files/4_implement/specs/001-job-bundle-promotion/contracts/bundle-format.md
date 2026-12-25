# Contract: `.jbundle` format, version 1

This is the planning contract for the public format (FR-001, FR-009). The published user document `docs/promotion/bundle-format.adoc` is written from it.

## Container

A ZIP archive (deflate or stored), media type `application/vnd.jenkins.jbundle`, extension `.jbundle`.

| Entry | Required | Content |
|-------|----------|---------|
| `manifest.json` | yes, first entry | UTF-8 JSON, below |
| `items/<seg>/…/<seg>/config.xml` | one per manifest item | the item's configuration XML |
| `secrets.bin` | only when `secrets.mode` is not `none` | sealed secret values |

`<seg>` is an item name percent-encoded (UTF-8, everything except `A-Z a-z 0-9 . _ -`). A folder's own configuration is `items/<folder>/config.xml`; its children are `items/<folder>/<child>/config.xml`.

No other entries are allowed. Readers MUST reject: a missing or non-first manifest; entries not named by the manifest; manifest items without an entry; duplicate entries; directory entries with content, symbolic links or any non-regular file type; segments that decode to an empty string, `.`, `..`, or contain `/` or `\`; names Jenkins does not accept as item names; any size or count over the controller's limits (measured while inflating).

## `manifest.json`

```json
{
  "formatVersion": 1,
  "source": { "url": "https://dev-ci.example.com/", "identityFingerprint": "sha256:…" },
  "exportedBy": "alice",
  "exportedAt": "2026-12-25T10:15:30Z",
  "jenkinsVersion": "2.x",
  "items": [
    { "path": ["payments"], "kind": "com.cloudbees.hudson.plugins.folder.Folder",
      "type": "FOLDER", "configSha256": "…", "secretStatus": "NONE", "secretCount": 0 },
    { "path": ["payments", "settlement-batch"], "kind": "project",
      "type": "JOB", "configSha256": "…", "secretStatus": "INCLUDED", "secretCount": 2 }
  ],
  "plugins": [ { "shortName": "cloudbees-folder", "version": "6.x" } ],
  "secrets": {
    "mode": "passphrase",
    "cipher": "AES-256-GCM",
    "nonce": "<base64, 12 bytes>",
    "kdf": { "name": "PBKDF2-HMAC-SHA256", "iterations": 600000, "salt": "<base64, 16 bytes>" }
  }
}
```

- `secretStatus`: `NONE` (the item stores no secrets), `INCLUDED`, or `OMITTED` (values were left out; the importer must supply them on the target).
- `secrets.mode`: `none`, `passphrase`, or `link`. For `link`, `kdf` is `{ "name": "ECDH-P256-HKDF-SHA256", "sourceEphemeralKey": "<base64 X.509 SubjectPublicKeyInfo>" }`; such bundles are produced only in answer to a controller-to-controller request and are not offered for download.
- For an uploaded bundle every manifest field is a claim by whoever made the file.

## Secrets

In each `config.xml`, a stored secret value is a text node. In a bundle that text is either:

- `{jbundle-secret:N}` — a reference to entry `N` of the sealed map (`INCLUDED`), or
- `********` — the value was omitted (`OMITTED`), exactly as Jenkins shows it to a user without Item/Configure.

`secrets.bin` is `AES-256-GCM(key, nonce, plaintext, aad)` with a 128-bit tag appended, where:

- `plaintext` = UTF-8 JSON `{ "1": "<secret>", "2": "<secret>", … }`
- `aad` = SHA-256 of the exact bytes of `manifest.json`
- `key` (`passphrase`) = PBKDF2-HMAC-SHA256(passphrase as UTF-8, salt, iterations, 32 bytes)
- `key` (`link`) = HKDF-SHA256(ECDH shared secret, salt = request nonce, info = `"jenkins-promotion-bundle-v1"`, 32 bytes)

Because the manifest holds every `configSha256` and is bound as `aad`, a holder of the key detects any change to the manifest, a configuration or the secrets. Passphrases shorter than 12 characters are refused at export.

## Never in a bundle

Credentials referenced by ID; credentials stored on a folder; a folder's promotion settings (sources, protected flag); build records, artifacts, workspaces, next build numbers.

## Compatibility

Readers reject `formatVersion` values they do not know. Unknown manifest fields are ignored. KDF and cipher parameters are read from the manifest; a reader refuses parameters weaker than the version 1 values.
