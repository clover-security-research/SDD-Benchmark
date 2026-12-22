# Contract: Bundle File Format v1

This is a public, documented format (FR-005). Operators may inspect and diff bundles with `unzip`, `jq` and `diff`. The format will be published as `docs/promotion-bundle-format.adoc` when it is implemented.

## 1. Container

- ZIP (deflate or stored). Media type `application/vnd.jenkins.bundle+zip`. Suggested file name `<item>-<yyyyMMdd-HHmmss>.jenkins-bundle.zip`.
- Limits, checked while streaming (FR-008):
  - compressed size ≤ `maxBundleBytes` (default 200 MB);
  - entries ≤ 10,000;
  - total inflated bytes ≤ 10 × `maxBundleBytes`, counted on the bytes actually inflated, not on the header claims.
- No directory entries are required. Directory entries, if present, must have no content and must match an allowed prefix.

## 2. Allowed entry names

```text
manifest.json
secrets.json
signature.json                       (optional for kind=EXPORT)
items/<s1>/config.xml
items/<s1>/jobs/<s2>/config.xml
items/<s1>/jobs/<s2>/jobs/<s3>/config.xml   … (any depth)
```

Regex: `^(manifest\.json|secrets\.json|signature\.json|items/[^/]+(/jobs/[^/]+)*/config\.xml)$`

A bundle is rejected before staging when any of these holds:

- An entry name is outside the allowed set.
- An entry name contains `\`, `:`, NUL, a leading `/`, or a `.` or `..` segment.
- An entry carries the symlink mode (`(extAttr >> 16) & 0170000 == 0120000`).
- An entry name appears twice.
- A segment `<sN>` fails `Jenkins.checkGoodName` or the target's `ProjectNamingStrategy`.

Each rejection returns the error code `BUNDLE_PATH_REJECTED` with the offending name (shown escaped).

## 3. `manifest.json`

```json
{
  "formatVersion": 1,
  "bundleId": "4b0f8c8e-6a1e-4bb5-9a43-0d3c0f9d7a11",
  "kind": "EXPORT",
  "source": { "rootUrl": "https://dev-ci.example/", "fingerprint": "8f:1a:…:c2" },
  "exportedBy": "alice",
  "exportedAt": "2026-12-13T10:15:30Z",
  "recipient": null,
  "secretsIncluded": "PARTIAL",
  "plugins": [ { "name": "workflow-job", "version": "1520.v56d65e3b_4566" } ],
  "items": [
    { "path": "mobile", "entry": "items/mobile/config.xml",
      "type": "com.cloudbees.hudson.plugins.folder.Folder", "isFolder": true,
      "secrets": "NONE", "sha256": "…" },
    { "path": "mobile/ios-nightly", "entry": "items/mobile/jobs/ios-nightly/config.xml",
      "type": "org.jenkinsci.plugins.workflow.job.WorkflowJob", "isFolder": false,
      "secrets": "INCLUDED", "sha256": "…" }
  ]
}
```

Rules:

- `items[*].path` and `items[*].entry` correspond as follows: `a/b/c` ⇔ `items/a/jobs/b/jobs/c/config.xml`.
- Parents are listed before their children. A child's parent must be either listed with `isFolder: true` or be the import destination itself, so an `items/x/jobs/y` entry needs `x` to be in the bundle.
- The entry set and the manifest items are equal, one-to-one.
- `sha256` is the lowercase hex digest of the entry bytes, and is verified.
- The manifest never contains a secret, a passphrase, a folder's promotion settings or protected flag, build records, or `nextBuildNumber`.

## 4. Item `config.xml`

This is the item's normal XStream serialisation, as `Items.XSTREAM2` produces it, which is the same as `GET config.xml` for a user with Item/Configure. One difference: every element text that is a decryptable `Secret` is replaced by one of these tokens:

| Token | Meaning |
|---|---|
| `{bundle-secret:sNNNN}` | Value present in `secrets.json`. |
| `{bundle-secret-omitted:sNNNN}` | Value deliberately left out (exporter lacked Item/Configure, FR-003). When the user lacks Item/Configure, other `ExtendedReadRedaction` extensions are also applied, as for `config.xml` today. |

`NNNN` is a decimal counter that is unique within the bundle. The tokens cannot match `Secret.ENCRYPTED_VALUE_PATTERN`.

## 5. `secrets.json`

Passphrase scheme (upload and download, Story 1):

```json
{
  "scheme": "passphrase-pbkdf2-sha256-aes256gcm",
  "kdf": { "salt": "base64(16)", "iterations": 600000 },
  "iv": "base64(12)",
  "ciphertext": "base64(AES-256-GCM(key, iv, aad=SHA256(manifest.json), plaintext))",
  "omitted": ["s0003"]
}
```

Target-identity scheme (pull and handoff, and request storage):

```json
{
  "scheme": "rsa-oaep256-aes256gcm",
  "recipient": "<target fingerprint>",
  "wrappedKey": "base64(RSA/ECB/OAEPWithSHA-256AndMGF1Padding(targetPublicKey, aesKey))",
  "iv": "base64(12)",
  "ciphertext": "base64(…)",
  "omitted": []
}
```

No secrets: `{ "scheme": "none", "omitted": [...] }`.

`plaintext` is UTF-8 JSON `{ "s0001": "<secret value>", … }`. Decryption failures give `WRONG_PASSPHRASE` under the passphrase scheme, or `BUNDLE_TAMPERED` or `BUNDLE_NOT_FOR_THIS_CONTROLLER` under the RSA scheme.

## 6. `signature.json`

```json
{
  "signer": "<source fingerprint>",
  "alg": "SHA256withRSA",
  "digests": { "manifest.json": "…", "secrets.json": "…", "items/mobile/config.xml": "…" },
  "value": "base64(signature over UTF-8 JSON of digests with keys sorted, no whitespace)"
}
```

- `kind=EXPORT`: optional. If present and the signer is not a pinned source, the preview shows "signed by unrecognised controller <fp>", which is information only.
- `kind=PULL` and `kind=HANDOFF`: required. The signer must equal the pinned `SourceLink.fingerprint`, otherwise `SOURCE_IDENTITY_CHANGED`.

## 7. Compatibility

- A reader rejects `formatVersion` > 1 with `BUNDLE_UNSUPPORTED_VERSION`.
- Unknown top-level JSON fields in the manifest are ignored, which allows forward-compatible additions.
