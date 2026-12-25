# Contract: Bundle Format

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Research**: [../research.md](../research.md) (R3–R6)

This is the format that operations staff can inspect with standard tools when they have the passphrase (FR-004). The same description ships as in-app help.

## Container

A ZIP archive (`.jenkinsbundle.zip`). Entries are UTF-8 and use forward slashes.

```text
bundle.jenkinsbundle.zip
├── manifest.json                       # Plaintext metadata (no secrets)
├── secrets.enc                         # Encrypted secret values (binary)
├── items/<relative-path>/config.xml    # One per job
└── folders/<relative-path>/config.xml  # One per folder
```

- A bundle contains at least one item.
- `<relative-path>` is the item's path below the export root, one segment per folder level, e.g. `items/team/build/deploy/config.xml` for a job `deploy` inside `team/build`.
- Entry names must not contain `..`, a leading `/`, or a backslash. Importers refuse such entries before writing anything.

## manifest.json

```json
{
  "formatVersion": 1,
  "source": {
    "address": "https://dev.example.com/",
    "fingerprint": "SHA256:…"
  },
  "exportedBy": "alice",
  "exportedAt": "2026-12-24T10:15:00Z",
  "pluginVersions": { "git": "5.4.0", "credentials": "1400.v1" },
  "protection": "passphrase",
  "kdf": {
    "algorithm": "PBKDF2WithHmacSHA256",
    "iterations": 600000,
    "salt": "base64…"
  },
  "items": [
    { "path": "team", "type": "folder" },
    { "path": "team/deploy", "type": "job" }
  ],
  "credentialReferences": ["deploy-ssh-key"]
}
```

Rules:

- `protection` is `passphrase` or `target-key`.
- With `passphrase`, the `kdf` object is required and `wrappedKey` is absent.
- With `target-key`, `wrappedKey` is required and `kdf` is absent. It holds the base64 RSA-OAEP (SHA-256) wrap of the content key, and `wrappedFor` names the target fingerprint.
- `credentialReferences` lists IDs only. It never holds credential values (FR-005).
- `items` lists every item in the bundle. Folder entries come before their contents.
- The manifest holds no secret value and no plaintext configuration.

## Configuration entries

Each `config.xml` is the item's Jenkins configuration with every stored secret replaced by a placeholder element text `{bundle-secret:<n>}`, where `<n>` is a zero-based index into `secrets.enc`.

Example:

```xml
<hudson.model.FreeStyleProject>
  <properties>
    <hudson.model.ParametersDefinitionProperty>
      <parameterDefinitions>
        <hudson.model.PasswordParameterDefinition>
          <name>DEPLOY_TOKEN</name>
          <defaultValue>{bundle-secret:0}</defaultValue>
        </hudson.model.PasswordParameterDefinition>
      </parameterDefinitions>
    </hudson.model.ParametersDefinitionProperty>
  </properties>
  …
</hudson.model.FreeStyleProject>
```

A configuration with no secret values contains no placeholder.

## secrets.enc

Binary. Layout:

```text
[ 12-byte nonce ][ AES-256-GCM ciphertext of UTF-8 JSON ][ 16-byte GCM tag ]
```

The AES key is:

- with `protection = passphrase`: `PBKDF2WithHmacSHA256(passphrase, salt, iterations, 256 bits)`;
- with `protection = target-key`: the content key, recovered by RSA-OAEP (SHA-256 MGF1) unwrap with the target's identity private key.

The plaintext JSON is an object mapping placeholder index to value:

```json
{ "0": "s3cr3t-value", "1": "another-value" }
```

Authenticated data is the manifest's `formatVersion` and `source.fingerprint` bytes, so changing the manifest breaks decryption.

A wrong passphrase makes GCM authentication fail. The importer then refuses before writing anything and reports only that the passphrase is wrong (FR-013, R21).

## Limits

- Total uncompressed size of all entries must not exceed the configured maximum (default 200 MB). Exceeding it refuses the operation with a message that names the limit (FR-006).
- Maximum number of items is not separately limited. Items are processed one at a time.

## Compatibility

- Importers accept `formatVersion` equal to the version they know. A higher major version is refused with a message that says the bundle was made by a newer Jenkins.
- Adding optional manifest keys does not change the version.
- Changing a placeholder syntax, the secrets layout or the key derivation requires a new `formatVersion`.

## Security notes

- Export is available to a user with `Item.EXTENDED_READ` on each item (R15). This is a flagged security decision in the spec.
- The passphrase is never stored by Jenkins (FR-012). On import, secrets are re-protected with the target's own `Secret` encryption and never written back in plaintext.
