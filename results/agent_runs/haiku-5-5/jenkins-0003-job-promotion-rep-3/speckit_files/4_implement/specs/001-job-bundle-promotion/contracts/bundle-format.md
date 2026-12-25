# Contract: Bundle Format

**Feature**: `001-job-bundle-promotion` | **Covers**: FR-001, FR-003, FR-005, FR-006, FR-007, FR-015, FR-020
**Owner**: `jenkins.bundle` (`BundleExportService`, `BundleInspector`, `BundleImportService`)

This contract is the public format operators inspect and diff with their own tools (FR-005). Changing it requires bumping `formatVersion`.

## Container

- ZIP archive, deflate compression, UTF-8 entry names, forward slashes.
- Files are written streaming, so entries appear in this order: `manifest.json`, then `items/...` entries in sorted path order, then `secrets.enc`.
- Maximum size enforced on upload (default 200 MB, FR-031). The reader stops at the limit before unpacking.

```text
bundle.zip
├── manifest.json
├── items/
│   ├── payments/
│   │   ├── folder.xml              # present when the group's configuration is included
│   │   ├── deploy/config.xml       # job
│   │   └── release/
│   │       ├── folder.xml
│   │       └── publish/config.xml
└── secrets.enc
```

## manifest.json

```json
{
  "formatVersion": 1,
  "sourceAddress": "https://ci-dev.example.org/",
  "sourceFingerprint": "3a:f1:...",
  "exporter": "alice",
  "exportedAt": "2026-12-24T15:00:00Z",
  "envelope": "passphrase",
  "secretsNotExported": 0,
  "undecryptableSecrets": 1,
  "plugins": [
    { "shortName": "credentials-binding", "version": "1.0" }
  ],
  "items": [
    {
      "path": "payments/deploy",
      "type": "job",
      "credentialRefs": ["payments-deploy-key"],
      "labelExpressions": ["linux && docker"]
    },
    { "path": "payments", "type": "group", "credentialRefs": [], "labelExpressions": [] }
  ]
}
```

Rules:
- `items` lists every path once (duplicates removed at export, rejected at import).
- `credentialRefs` contains IDs only (FR-006). Values are never present.
- `sourceAddress` and `exporter` are informational. They are not used for authorization.
- Unknown fields are ignored on read, to allow forward-compatible additions within `formatVersion` 1.

## Item XML

- `config.xml` is the item's Jenkins configuration XML, as Jenkins writes it.
- Every `Secret` value is replaced with a placeholder `{secret:<n>}`, where `<n>` indexes the ordered list in `secrets.enc`. Placeholders are plain text and never contain ciphertext.
- Credential IDs stay as written in the XML (FR-006).
- Items the exporter cannot read are not included. Folder export includes every item the exporter can see (FR-002).

## secrets.enc

Binary envelope, followed by the encrypted payload.

```text
magic        4 bytes   "JBSE"
version      1 byte    0x01
mode         1 byte    0x01 = passphrase, 0x02 = target
header       length-prefixed UTF-8 JSON (see below)
iv           12 bytes
ciphertext   AES-256-GCM ciphertext, tag appended (16 bytes)
```

Header JSON:

- Passphrase mode: `{"kdf":"PBKDF2WithHmacSHA256","iterations":600000,"salt":"<base64>"}`.
- Target mode: `{"wrap":"RSA-OAEP-SHA256","wrappedKey":"<base64>","targetFingerprint":"<hex>"}`.

Plaintext payload (before encryption) is UTF-8 JSON: `{"secrets":[{"index":0,"value":"..."} | {"index":1,"notExported":true} | ...]}`. Each `value` is the plaintext secret. This payload exists only in memory and only inside the encrypted envelope.

Rules:
- Passphrase: 256-bit key from PBKDF2 over the passphrase with the stored salt. Passphrase is never stored or logged.
- Target: random 256-bit data key, wrapped with the target's RSA public key (OAEP, SHA-256 MGF1). The target unwraps with its own identity private key (FR-020).
- The header bytes (magic through header) are GCM additional authenticated data, so changing the header fails authentication.
- Staging: after a passphrase upload is verified, the staged copy is re-sealed in target mode to the importing controller's own identity key. The passphrase is typed once and no plaintext reaches disk (implementation decision; see `tasks.md`).
- Any authentication failure (wrong passphrase, altered bytes, wrong target key) returns one error, "passphrase or bundle is invalid", and no preview is produced (spec Story 3, scenario 3).
- Wrong passphrase is reported without revealing which part was wrong.

## Export rules by caller (FR-004)

| Caller permission on item | Secret handling |
|---------------------------|-----------------|
| `Item.CONFIGURE` | Real value in `secrets.enc`; `secretsNotExported` not incremented. |
| `Item.READ` only | `{"notExported":true}` marker; `secretsNotExported` incremented. |
| Cannot decrypt on source | `{"notExported":true}` marker; `undecryptableSecrets` incremented; bundle still produced (spec edge case). |

## Inspection without passphrase (FR-005)

`BundleInspector` reads `manifest.json` and the `items/` structure. It never reads `secrets.enc` plaintext and never prompts for a passphrase. The inspection output is the manifest plus per-item XML sizes.

## Compatibility

- Bundles with `formatVersion` greater than the supported version are refused, with the version shown.
- Bundles exported by older or newer Jenkins versions are accepted when `formatVersion` matches. Plugin version differences produce warnings only (FR-009).

## Security properties checked by tests

- No plaintext secret in ZIP entries other than inside `secrets.enc` ciphertext.
- Modifying any byte of `secrets.enc` fails authentication.
- Path traversal (`..`, absolute paths, backslashes) is rejected at read.
- Entries outside the declared `items` list are rejected.
