# Contract: `.jbundle` format, version 1

Covers FR-001, FR-004, FR-005, FR-007–FR-009, FR-023. This is the source for the user-facing `docs/promotion/bundle-format.adoc`.

## Container

- ZIP archive, file extension `.jbundle`, media type `application/vnd.jenkins.jbundle+zip`.
- Entry names are UTF-8, `/`-separated. Only these entries are allowed:

| Entry | Required | Content |
|---|---|---|
| `manifest.json` | yes, first entry | UTF-8 JSON, below |
| `items/<item path>/config.xml` | one per manifest item | the item's configuration XML |
| `secrets.bin` | only if the manifest has `secrets` | encrypted secret values |

- `<item path>` is the item's path relative to the parent of the exported item: exporting folder `payments` yields `payments`, `payments/settlement-batch`, `payments/nightly/reconcile`, …; exporting a single job yields one path with one segment.
- Parents precede children. A folder's own configuration is `items/<folder path>/config.xml`.

## `manifest.json`

```json
{
  "formatVersion": 1,
  "source": { "url": "https://dev-ci.example.com/", "fingerprint": "3f:9a:…:c1" },
  "exporter": "alice",
  "exportedAt": "2026-12-26T10:15:30Z",
  "items": [
    { "path": "payments", "kind": "FOLDER", "rootElement": "com.cloudbees.hudson.plugins.folder.Folder",
      "sha256": "…", "secretCount": 0 },
    { "path": "payments/settlement-batch", "kind": "JOB", "rootElement": "project",
      "sha256": "…", "secretCount": 2 }
  ],
  "plugins": { "cloudbees-folder": "6.999", "git": "5.7.0" },
  "withoutSecrets": [ "payments/legacy-report" ],
  "secrets": {
    "kdf": "PBKDF2-HMAC-SHA256", "iterations": 600000, "salt": "<base64, 16 bytes>",
    "cipher": "AES-256-GCM", "nonce": "<base64, 12 bytes>"
  }
}
```

- `source`, `exporter` and `exportedAt` are statements by whoever produced the file. An importing controller presents them as *claimed by the bundle* (FR-024).
- `withoutSecrets` lists items whose secrets were left out because the exporter lacked Item/Configure on them or because no passphrase export was requested.
- `secrets` is absent when the bundle carries no secret values.
- The manifest never contains folder promotion settings, skipped item names, or anything about items not in the bundle.

## Secrets in configurations

A configuration in a bundle never contains a value encrypted with a controller key. Each stored secret position holds one of:

| Text | Meaning |
|---|---|
| `@jbundle-secret:<n>@` | value number `n` (0-based, per item) is in `secrets.bin` |
| `@jbundle-secret-omitted@` | the value was not exported |

Credentials referenced by ID are ordinary text (the ID); the credential itself is never exported (FR-007).

## `secrets.bin`

- Plaintext before encryption: UTF-8 JSON `{ "<item path>": ["<value 0>", "<value 1>", …], … }`.
- Key: PBKDF2-HMAC-SHA256(passphrase as UTF-8, `salt`, 600,000 iterations, 32 bytes).
- Encryption: AES-256-GCM with `nonce`, 128-bit tag appended.
- Additional authenticated data: SHA-256 of the UTF-8 bytes of the manifest's `items` array serialized as the concatenation, in order, of `path`, `\n`, `kind`, `\n`, `sha256`, `\n` for each item.
- File content: ciphertext followed by tag. Nothing else.
- Passphrase: at least 12 characters (14 on controllers running in FIPS mode). It is not stored anywhere.

Without the passphrase the configurations remain readable and importable ("import without secrets"); the secret values are not recoverable.

## Validation by an importing controller

A bundle is refused in full, before anything is staged, when any of these holds:

1. Not a ZIP, `manifest.json` missing/not first/not valid JSON, or `formatVersion` ≠ 1.
2. Upload size, running expanded size or entry count exceeds the administrator's limits.
3. An entry name is not one of the three allowed forms; contains `\`, a leading `/`, an empty segment, `.` or `..`; or a path segment is not a valid item name.
4. Duplicate entry names or item paths (also when compared case-insensitively).
5. The entries and the manifest's `items` do not correspond one to one, or an entry's SHA-256 differs from the manifest's.
6. An item's parent path is neither another item of kind `FOLDER` in the bundle nor the root.
7. A configuration is not well-formed XML, its root element differs from `rootElement`, or it contains a secret placeholder with an index ≥ `secretCount`.
8. `secrets` present without `secrets.bin` or the reverse.
9. Passphrase supplied and authentication of `secrets.bin` fails (wrong passphrase or altered file) → refused, nothing staged; the user may retry or choose import without secrets.

## Bundles pulled over a link

A bundle travelling inside an encrypted controller-to-controller response (see [peer-protocol.md](./peer-protocol.md)) uses the same layout with one difference: it has no `secrets` manifest section and no `secrets.bin`; when the acceptance includes secrets, the values are in an entry `secrets.json` with the plaintext layout described above, protected by the encryption of the response as a whole. `secrets.json` is refused in an uploaded bundle.

## Inspecting a bundle

`inspect-bundle` (see [cli.md](./cli.md)) prints the manifest and, per item, path, kind, number of secrets and whether they are present, omitted or protected. It never asks for a passphrase and never prints secret values.

## Compatibility

`formatVersion` changes only for incompatible changes. Unknown manifest fields are ignored by readers of the same version.
