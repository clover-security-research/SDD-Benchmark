# Bundle Format v1 (`.jbundle`)

ZIP archive, UTF-8 names, forward slashes, no symlinks, no duplicate entries.

```text
manifest.json
secrets.json                       # present when secretsMode != none
items/<relative/path>/config.xml   # folders: folder's own config; nested items below
```

`manifest.json`: see [data-model.md](../data-model.md#manifest). Every `config.xml` path must correspond to a manifest item; anything else is rejected.

Secrets: in `config.xml`, each secret value is replaced by `{{secret:<n>}}`. `secrets.json`:
```json
{"version":1,"mode":"passphrase","kdf":{"alg":"PBKDF2WithHmacSHA256","iterations":600000,"salt":"<b64>"},
 "cipher":{"alg":"AES-256-GCM","iv":"<b64>"},"ciphertext":"<b64>"}
```
Decrypted payload: `{"<item path>":{"<n>":"<value>"}}`. Mode `recipient` replaces `kdf` with `{"recipient":"<fingerprint>","wrappedKey":"<b64 RSA-OAEP-SHA256>"}`. AAD = SHA-256 of `manifest.json`.

Limits: configured max size (expanded), max entries 100,000, per-entry cap = max size. Credentials-plugin credentials are never included.
