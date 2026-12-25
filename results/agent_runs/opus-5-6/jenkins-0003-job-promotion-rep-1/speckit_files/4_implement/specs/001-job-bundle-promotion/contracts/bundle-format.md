# Contract: `.jbundle` Format, Version 1

A bundle is a zip file. Text is UTF-8. Binary values in JSON are standard base64.

```text
manifest.json
secrets.json                       only when there are secrets
items/<path>/config.xml            one per item, folders included
```

`<path>` is the item's path starting at the exported item's own name: exporting `teams/payments` gives `items/payments/config.xml` and `items/payments/settlement-batch/config.xml`. Other entries, directory entries with content, and duplicates are refused, except for `promotion.xml` beside a configuration, which is ignored.

## `manifest.json`

```json
{
  "formatVersion": 1,
  "bundleId": "7a0c…",
  "exportedAt": "2027-03-09T10:15:00Z",
  "exportedBy": "alice",
  "source": { "rootUrl": "https://dev-ci.example.com/", "fingerprint": "SHA256:…" },
  "items": [
    { "path": "payments/settlement-batch",
      "type": "hudson.model.FreeStyleProject",
      "sha256": "…", "withheld": 0 }
  ],
  "plugins": [ { "name": "git", "version": "5.7.0" } ],
  "omittedItems": 0
}
```

- `fingerprint` is empty if the source has no identity.
- `omittedItems` counts only items the exporter was allowed to know about. Names are told to the exporter, not written here.
- Readers ignore unknown fields and refuse an unknown `formatVersion`.
- All fields are claims by whoever made the file.

## Placeholders in configurations

| Text | Meaning |
|---|---|
| `{jbundle:<bundleId>:secret:<n>}` | Value is entry `n` of `secrets.json` |
| `{jbundle:<bundleId>:withheld:<n>}` | A secret existed but was left out |

A placeholder is always the entire text or attribute value. Jenkins ciphertext in a configuration makes the bundle invalid.

## `secrets.json`

```json
{
  "mode": "passphrase",
  "kdf": { "algorithm": "PBKDF2WithHmacSHA256", "iterations": 600000, "salt": "…" },
  "check": { "nonce": "…", "ciphertext": "…" },
  "secrets": [
    { "n": 1, "item": "payments/settlement-batch",
      "field": "/project[1]/properties[1]/…/defaultValue[1]",
      "nonce": "…", "ciphertext": "…" }
  ]
}
```

- **Passphrase mode**: 32-byte key from the passphrase's UTF-8 bytes. `iterations` must be 600000 and the salt 16 bytes; anything else is refused.
- **Recipient mode**: `kdf` is replaced by `"recipient": { "fingerprint": "SHA256:…", "wrappedKey": "…" }`. The 32-byte key is wrapped with RSA-OAEP, SHA-256 and MGF1-SHA-256. It is valid only inside a signed controller response, never as a file.
- **Encryption**: AES-256-GCM, unique random 12-byte nonce, 16-byte tag appended to the ciphertext.
- `field` is the element's path with 1-based positions among siblings of the same name. An attribute ends in `/@name`.

### Additional authenticated data

Each string is encoded as a 4-byte big-endian byte length followed by its UTF-8 bytes. Concatenate in this order:

1. `jbundle-v1-secret`
2. `bundleId`
3. Lower-case hex SHA-256 of the exact `manifest.json` bytes
4. `item`
5. `field`
6. `n` in decimal

`check` encrypts an empty value with label `jbundle-v1-check` and items 2 and 3 only. It separates a wrong passphrase or altered manifest from other errors, and is verified first.

## Reading order

1. Limits, entry names and structure.
2. Manifest and the SHA-256 of every configuration.
3. `check`, then every secret.
4. XML with DTDs and external entities disabled.

Any failure refuses the entire bundle.
