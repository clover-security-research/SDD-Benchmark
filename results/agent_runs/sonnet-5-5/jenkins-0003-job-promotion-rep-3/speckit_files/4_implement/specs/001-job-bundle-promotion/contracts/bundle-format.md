# Bundle Format (`.jbundle`, version 1)

Zip archive, UTF-8 names, `/` separators.

```
manifest.json
items/<relative/path>/config.xml     # folder config at items/<folder>/config.xml; nested items below
secrets.json                          # absent if secretsMode = none
```
**Rules (validated before use)**: total size ≤ configured max; no absolute paths, `..`, backslashes, duplicates; every `items/` entry listed in manifest and vice versa; per-entry digest matches `configSha256`; entry count and expansion ratio bounded.

**manifest.json**: see data-model.md Manifest.

**secrets.json** (envelope):
```json
{"mode":"passphrase","kdf":"PBKDF2WithHmacSHA256","iterations":600000,"salt":"<b64>","iv":"<b64>","ciphertext":"<b64 AES-256-GCM>"}
{"mode":"recipient","recipientFingerprint":"…","wrappedKey":"<b64 RSA-OAEP>","iv":"…","ciphertext":"…"}
```
Plaintext payload: `{"<itemPath>":{"<locator>":"<secret>"}}`; configs hold `{bundle-secret:<locator>}` placeholders. A wrong passphrase fails GCM authentication and is reported before any preview.
`bundle-inspect` prints manifest, item paths and (with passphrase) the decrypted secrets section as JSON.
