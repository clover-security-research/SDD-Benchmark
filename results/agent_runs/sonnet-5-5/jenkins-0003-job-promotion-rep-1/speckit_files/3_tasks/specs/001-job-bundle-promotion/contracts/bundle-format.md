# Contract: `.jbundle` format (v1)

Source for the published "Bundle format reference" (FR-005, FR-036).

```
manifest.json
items/<path>/config.xml          one per item; folders' children are sub-paths
secrets.enc                      optional
```
Media type `application/vnd.jenkins.jbundle+zip`, extension `.jbundle`. Standard ZIP (deflate), UTF-8 names, no encryption at ZIP level.

## manifest.json
```json
{
  "formatVersion": 1,
  "sourceUrl": "https://dev-ci.example.com/",
  "sourceFingerprint": "<sha256 hex of source public key>",
  "exportedBy": "alice", "exportedAt": "2026-12-24T10:15:30Z",
  "items": [{"path":"payments","type":"cloudbees.folder.Folder|...","configSha256":"…","secretsOmitted":false},
            {"path":"payments/settlement-batch","type":"hudson.model.FreeStyleProject","configSha256":"…","secretsOmitted":false}],
  "plugins": [{"shortName":"git","version":"5.2.0"}],
  "secrets": {"mode":"passphrase","count":3}
}
```
`configSha256` covers the `config.xml` bytes in the bundle (markers included), so tampering with configs is detectable. Manifest ↔ archive entries must match one-to-one.

## Secret markers
Each secret value in `config.xml` is replaced with `{jbundle-secret:N}` (N = 0-based, unique per bundle). With `secretsOmitted:true` (D1) the value is empty and no marker exists.

## secrets.enc (binary)
```
magic "JBSE" | u8 version=1 | u8 mode (1=passphrase, 2=recipient) | mode header | u32 len | ciphertext+tag
mode 1 header: u32 iterations (600000) | 16-byte salt | 12-byte nonce
mode 2 header: u16 fingerprint-len | target fingerprint | u16 wrapped-key-len | RSA-OAEP(SHA-256) wrapped AES key | 12-byte nonce
```
Cipher AES-256-GCM; AAD = SHA-256 of `manifest.json`. Plaintext (before encryption) is UTF-8 JSON `{"N":"value",…}`. Mode 1 key = PBKDF2-HMAC-SHA256(passphrase, salt, iterations, 256 bit). Wrong passphrase or any tampering yields an authentication failure, reported as "wrong passphrase or corrupted bundle"; nothing is partially used.

## Reader safety limits (FR-014)
Path containment after normalisation; max entries 100,000; max single entry 64 MiB uncompressed; total uncompressed ≤ 10× bundle limit and compression ratio ≤ 100:1 per entry; duplicate and case-colliding names rejected; names validated per item-name rules; reject symlink/extra-field tricks by never extracting to disk with entry names (entries are streamed into the staging layout under generated names).

## Inspection
Listing, config display and diff operate without the passphrase; secret values are never printed (shown as `••••`). Two bundles diff by `configSha256` then by masked text.
