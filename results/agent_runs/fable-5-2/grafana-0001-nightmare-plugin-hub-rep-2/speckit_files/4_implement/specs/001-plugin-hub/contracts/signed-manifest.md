# Contract: Account-signed Manifest and Verification Rules

## Format

The existing v2 plugin manifest (`MANIFEST.txt`, OpenPGP clear-signed JSON, see `pkg/plugins/manager/signature/manifest.go`) with one new signature type and one new optional field. It is produced only by the hub, stored detached in the catalog entry, and written into the plugin directory by the stack at install.

```json
{
  "manifestVersion": "2.0.0",
  "signatureType": "account",
  "signedByOrg": "<account_id>",
  "signedByOrgName": "<account display name>",
  "plugin": "acme-snowflake-datasource",
  "version": "1.4.0",
  "time": 1798156800000,
  "keyId": "acct-7f3c…",
  "rootUrls": ["https://prod.grafana.example.com/"],
  "files": {
    "plugin.json": "<sha256>",
    "module.js": "<sha256>",
    "bin/driver.so": "<sha256>"
  },
  "assets": [
    { "path": "bin/driver.so", "url": "https://artifacts.example.com/driver.so" }
  ]
}
```

- `files` lists every file of the installed plugin, including each asset path. `MANIFEST.txt` itself is excluded, as today.
- `assets[].path` must appear in `files`; the checksum used to verify the asset is the signed `files` value.
- `rootUrls` is mandatory and non-empty for `account`.

## Verification rules (stack)

Applied in `pkg/plugins/manager/signature` for manifests declaring `signatureType: "account"`. All must hold, otherwise the signature status is `invalid` (or `modified` for content mismatches) and the plugin does not load:

1. The Hub gate (toggle and licence) is enabled on this instance.
2. `keyId` resolves in the **account keyring** of the last synced snapshot with state `active` or `trusted`. The Grafana key retriever is never consulted for this type.
3. The clear-sign signature verifies with that key.
4. `signedByOrg` equals the instance's configured `account_id`.
5. `manifestVersion` is 2.x and `rootUrls` contains a URL **exactly** matching the instance's app URL (scheme, host, port, cleaned path). No glob matching.
6. `plugin` and `version` equal the plugin's `plugin.json`.
7. Every file in `files` exists with the listed SHA-256, and no file other than `MANIFEST.txt` exists that is not listed (existing behaviour).

For every other `signatureType` the existing path is used unchanged, with one addition: a `keyId` with the reserved `acct-` prefix is rejected, so an account key can never verify a manifest claiming a Grafana-issued level (FR-020).

## Load gate (stack)

After signature validation, for a plugin whose verified type is `account`:

- SHA-256 of the on-disk `MANIFEST.txt` must equal `manifestDigest` of an entry with status `approved` in the snapshot → otherwise plugin error `notApproved` / `revoked` / `unknownEntry`.

For a plugin whose id is on the account's internal list: verified type must be `account` and the gate above must pass, irrespective of `allow_loading_unsigned_plugins`.

## Compatibility

- `plugins.SignatureType.IsValid()` gains `account`; older Grafana versions reject the type as invalid, which fails closed.
- Frontend `PluginSignatureType` gains `account` with its own badge text.
