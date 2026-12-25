# Contract: Bundle Format (version 1)

A bundle is a ZIP archive. This document is the public format reference required by FR-010; operations teams may read bundles with any ZIP, JSON and XML tool.

## Entries

| Entry | Required | Content |
|---|---|---|
| `manifest.json` | yes | UTF-8 JSON, ≤ 4 MiB |
| `items/<name>/config.xml` | ≥ 1 | configuration of a top-level item of the bundle |
| `items/<folder>/<name>/config.xml` | | configuration of an item inside `<folder>`; any depth |
| `secrets.json` | no | UTF-8 JSON; protected secret values |

- The relative item path is the entry name without the leading `items/` and the trailing `/config.xml`; segments are item names.
- A nested item requires the `config.xml` of each folder above it to be present in the same bundle.
- No other entry (including directory entries with content, comments used as data, or encrypted ZIP entries) is allowed.

## `manifest.json`

```json
{
  "formatVersion": 1,
  "bundleId": "5f0c…32 hex…",
  "source": { "url": "https://dev-ci.example/", "fingerprint": "sha256:ab12…" },
  "exportedBy": "alice",
  "exportedAt": "2026-12-24T10:15:30Z",
  "items": [
    { "path": "team", "kind": "folder", "type": "com.cloudbees.hudson.plugins.folder.Folder",
      "sha256": "…", "secrets": "none" },
    { "path": "team/build", "kind": "job", "type": "project",
      "sha256": "…", "secrets": "included" }
  ],
  "plugins": [ { "name": "git", "version": "5.7.0" } ],
  "omittedItemCount": 2
}
```

- `items[].type` is the root element name of the item's `config.xml`.
- `items[].sha256` is the SHA-256 of the exact bytes of that item's `config.xml` entry.
- `items[].secrets`: `none` (the configuration holds no secret), `included` (values are in `secrets.json`), `omitted` (values were left out).
- Unknown top-level members are ignored by readers; unknown `formatVersion` is rejected.

For an uploaded bundle every manifest field is a claim by whoever produced the file. Importers recompute digests, item types and plugin references from the entries and display `source`, `exportedBy` and `exportedAt` as "claimed by the bundle".

## Secrets inside `config.xml`

Wherever the source configuration held a value protected by the controller's secret protection, the bundle's `config.xml` holds one of:

| Token | Meaning |
|---|---|
| `{jenkins-bundle-secret:N}` | value number `N` (0-based, per item) is in `secrets.json` |
| `{jenkins-bundle-secret-omitted}` | the value was not exported; it will be blank on import |

A bundle never contains a secret in the source controller's own encrypted form, and never in plain text. Values that a plugin stores unprotected in its configuration travel unchanged, as they do in `config.xml` today.

## `secrets.json`

Common shape:

```json
{
  "version": 1,
  "mode": "passphrase",
  "cipher": "AES-256-GCM",
  "items": {
    "team/build": [ { "n": 0, "iv": "<base64 12 bytes>", "ct": "<base64 ciphertext||tag>" } ]
  }
}
```

Associated data for each value: `"jenkins-bundle-v1" ‖ len(bundleId) ‖ bundleId ‖ len(path) ‖ path ‖ n` (lengths as 4-byte big-endian, `n` as 4-byte big-endian; for `recipient` mode the request nonce is appended the same way). A value therefore decrypts only at its own position in its own bundle.

### Mode `passphrase` (exported files)

Additional members:

```json
"kdf": { "algorithm": "PBKDF2-HMAC-SHA256", "iterations": 600000, "salt": "<base64 16 bytes>" },
"manifestMac": "<base64 HMAC-SHA256>"
```

- Key material: 64 bytes from the KDF; bytes 0–31 are the AES key, bytes 32–63 the MAC key.
- `manifestMac` is HMAC-SHA256 over the exact bytes of the `manifest.json` entry. Because the manifest lists the digest of every `config.xml`, a correct passphrase also proves that no configuration was altered.
- Readers accept `iterations` from 600,000 to 10,000,000 only.
- Passphrases shorter than 12 characters are refused at export.

### Mode `recipient` (pulled over a controller link)

Additional members:

```json
"recipient": "sha256:<fingerprint of the target controller>",
"wrappedKey": "<base64 RSA-OAEP(SHA-256, MGF1-SHA-256) of the 32-byte AES key>"
```

Recipient-mode bundles exist only inside a controller-link response. A controller refuses one that arrives by upload or CLI.

## Limits (defaults, administrator-adjustable)

| Limit | Default |
|---|---|
| archive size as transferred | 200 MiB |
| total inflated size | 200 MiB (counted while inflating) |
| items | 5,000 |
| item name | must pass the controller's item-name rules |

## Rejection rules (whole bundle, before anything is staged)

1. Not a readable ZIP, missing or oversized `manifest.json`, unknown `formatVersion`.
2. Any limit exceeded.
3. Entry name that is absolute, contains `\`, a control character, an empty, `.` or `..` segment, or does not match the entry table above.
4. Item name that is not a legal item name on the importing controller.
5. Duplicate item path (exact, or equal after Unicode NFC normalisation).
6. Nested item without its parent folder's entry.
7. Manifest item set differs from the `config.xml` entries, or a digest differs.
8. `config.xml` that is not well-formed XML, or contains a DOCTYPE.
9. Placeholder numbering that does not match `secrets.json` for the item (missing, extra or duplicate `n`), or placeholders with `secrets: "none"`.
10. `secrets.json` with mode `recipient` outside a verified pull.
11. With a passphrase supplied: MAC or any value fails to verify (reported as "wrong passphrase or altered bundle").

## Never in a bundle

Build records, artifacts, workspaces, next build number, promotion settings (protected flag, linked sources), promotion history, promotion requests, credentials held in a separate credentials store (only their identifiers, as part of the item configuration).
