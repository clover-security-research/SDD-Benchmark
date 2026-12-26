# Contract: Bundle Format, Version 1

A `.jbundle` file is a zip archive. This contract is the basis for `docs/job-bundle-format.adoc` (FR-010).

## Entries

| Entry | Content |
|---|---|
| `manifest.json` | Required, exactly one, UTF-8 |
| `<path>/config.xml` | One per item, including each folder |
| `<path>/secrets.enc` | Only for items with exported secrets |

The last segment gives the entry's kind and everything before it is the item path. An item named `config.xml` is therefore unambiguous, although some unzip tools cannot extract it beside its folder's own file.

## Manifest

```json
{
  "formatVersion": 1,
  "bundleId": "6f0c…",
  "createdAt": "2026-12-26T09:30:00Z",
  "exportedBy": "asha",
  "source": { "rootUrl": "https://dev-ci.example.com/", "fingerprint": "SHA256:…" },
  "protection": {
    "scheme": "passphrase",
    "kdf": "PBKDF2WithHmacSHA256",
    "iterations": 600000,
    "salt": "base64, 32 bytes"
  },
  "items": [
    {
      "path": "payments/settlement-batch",
      "type": "hudson.model.FreeStyleProject",
      "configSha256": "hex",
      "secrets": ["/project/builders/hudson.tasks.Shell[1]/token"],
      "omittedSecrets": [{ "locator": "/project/publishers/…", "reason": "NO_PERMISSION" }]
    }
  ],
  "plugins": [{ "id": "git", "version": "5.7.0" }],
  "incomplete": false
}
```

- `source.fingerprint` is absent when the source has no identity.
- `protection` is absent when the bundle has no secrets. For the `controller` scheme it is `{ "scheme": "controller", "targetFingerprint", "destinationFolder", "expiresAt", "wrappedKey" }`.
- Omission reasons: `NO_PERMISSION`, `NO_PASSPHRASE`, `NOT_TRANSPORTABLE`.
- `incomplete` is true when items were left out. They are not named.
- Unknown fields are ignored. An unknown `formatVersion` or `scheme` is refused.

## secrets.enc

`nonce (12 bytes) || AES-256-GCM ciphertext and 16-byte tag`. The plain text is a JSON array of `{ "locator", "value" }`.

Authenticated data is these UTF-8 lines joined with `\n`:

```text
jenkins-bundle-secrets-v1
<bundleId>
<item path>
<configSha256>
```

- **passphrase**: the 256-bit PBKDF2 output is the AES key. The passphrase is encoded as UTF-8 and has at least 14 characters.
- **controller**: the AES key is random and wrapped with RSA-OAEP (SHA-256, MGF1-SHA-256). The label is `jenkins-bundle-key-v1`, the bundle ID, target fingerprint, destination folder and expiry time, joined with `\n`. Handoff bundles expire after 10 minutes, with the clock tolerance of the exchange protocol.

## Configuration content

- Secret fields are present but empty.
- Folder credential stores are removed.
- The next build number, protected flag, source links and history are never included, because they are not in `config.xml`.

## Reasons to refuse a bundle

All are checked before a preview is created:

- Larger than the size, expanded-size or item limit, or one `config.xml` over 50 MB
- Missing or repeated manifest, unlisted entry, or listed item without an entry
- Absolute path, `..`, `.`, empty segment, backslash, invalid item name, or surrounding spaces
- Paths that are equal when case is ignored
- `configSha256` or `type` that does not match the content
- Document type declaration or malformed XML
- Value already encrypted for the importing controller
- Secrets that fail to decrypt, locators that do not exist, or locators that are not empty
- `controller` scheme for another target, another destination folder, or past its expiry
