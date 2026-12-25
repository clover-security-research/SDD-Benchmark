# Contract: `.jbundle` format, version 1

A ZIP file. Entry names are UTF-8 with `/` separators.

| Entry | Content |
|---|---|
| `items/<relative path>/config.xml` | One per item, UTF-8, with secrets replaced by placeholders |
| `secrets.enc` | Present exactly when `protection` is present |
| `manifest.json` | Described below |

## Manifest

```json
{
  "format": "jenkins-job-bundle",
  "version": 1,
  "createdAt": "2027-01-15T10:00:00Z",
  "source": { "url": "https://dev-ci.example/", "fingerprint": "SHA256:…", "jenkinsVersion": "2.591" },
  "exportedBy": "priya",
  "protection": {
    "kdf": "PBKDF2WithHmacSHA256", "iterations": 600000, "salt": "<base64, 16 bytes>",
    "cipher": "AES-256-GCM", "iv": "<base64, 12 bytes>"
  },
  "items": [{
    "path": "arcade/build",
    "type": "hudson.model.FreeStyleProject",
    "sha256": "<hex digest of config.xml>",
    "secrets": [
      { "id": 1, "element": "/project/builders[1]/…/password", "codec": "secret", "state": "included" },
      { "id": 2, "element": "/project/…/token", "codec": "secret", "state": "omitted" }
    ]
  }],
  "plugins": { "git": "5.7.0" }
}
```

- `protection` is absent if no passphrase was used. Then no secret may have state `included`.
- `state` is `included`, `omitted` (exporter lacked permission) or `unsupported` (no codec).
- `fingerprint` is empty if the source has no instance identity.
- The placeholder in the XML is `jbundle-secret:<id>`, unique in the bundle. It has meaning only at the declared `element`.

## Protected section

- Passphrase: UTF-8, at least 14 characters. Key: 256-bit PBKDF2 output.
- Plaintext: JSON object from secret `id` to `{"codec": "...", "value": "<base64>"}`; it may be empty.
- Additional authenticated data: ASCII `jbundle/1`, a newline, then the exact bytes of `manifest.json`.
- The 16-byte GCM tag follows the ciphertext.

## A reader must reject

- an unknown `format` or `version`, or KDF or cipher values other than those above;
- entries not listed here or not in the manifest, manifest items without an entry, or digest mismatches;
- duplicate or case-colliding names, absolute paths, `.` or `..`, backslashes, invalid item names, or links;
- content over the configured size, expanded size or item limits, counted while reading;
- XML with a DOCTYPE, placeholders that do not match the manifest, or values encrypted with the reader's own key;
- a passphrase supplied for an unprotected bundle, or a protected bundle without the correct passphrase.

Wrong passphrase and altered content give the same message. Unprotected bundles have no tamper protection, and the preview says so.

Version 1 readers reject any later version. Unknown manifest fields within version 1 are errors.
