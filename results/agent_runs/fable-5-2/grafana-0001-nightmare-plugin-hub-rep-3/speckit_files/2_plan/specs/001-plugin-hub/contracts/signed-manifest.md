# Contract: Account-Signed Manifest and Verification

What a plugin author (or their release pipeline) must produce, and exactly what Grafana checks. Extends the existing
`MANIFEST.txt` format read by `pkg/plugins/manager/signature/manifest.go`; plugins signed by Grafana are unaffected.

## Manifest

A clear-signed OpenPGP message whose plaintext is JSON:

```json
{
  "manifestVersion": "2.0.0",
  "signatureType": "private",
  "signedByOrg": "<account_id>",
  "signedByOrgName": "<account display name>",
  "plugin": "acme-orders-datasource",
  "version": "1.4.0",
  "time": 1766620800000,
  "keyId": "<16-hex key id of an account signing key>",
  "rootUrls": ["https://stack-a.acme.example/"],
  "files": { "plugin.json": "<sha256 hex>", "module.js": "<sha256 hex>", "img/logo.svg": "<sha256 hex>" },
  "assets": { "img/logo.svg": "https://artifacts.acme.example/orders/1.4.0/logo.svg" }
}
```

| Field | Rule for account-signed manifests |
|---|---|
| `manifestVersion` | `2.x` |
| `signatureType` | exactly `private` — `grafana`, `commercial`, `community`, `private-glob` are invalid with an account key |
| `signedByOrg` | must equal the instance's `[plugin_hub] account_id` |
| `plugin`, `version` | must equal `plugin.json` |
| `keyId` | must identify exactly one key of this account, and no Grafana key |
| `rootUrls` | required, non-empty; one must equal this instance's app URL (scheme, host, path); no glob matching |
| `files` | every file in the plugin directory except `MANIFEST.txt`, with its SHA-256 |
| `assets` | optional; path → `https` URL; every path must also be in `files`; assets are not in the archive |

The manifest is produced either by `POST /api/plugin-hub/signing/sign` (managed key; the server fills
`signatureType`, `signedByOrg`, `signedByOrgName`, `keyId`, `time`) or by the customer's own tooling with an
imported key.

## Trust domains

| Domain | Keys | May yield |
|---|---|---|
| `grafana` | Existing key store / static key, refreshed from grafana.com per existing settings | Whatever grafana.com signed — unchanged behaviour |
| `account` | `plugin_hub_signing_key` rows for this account, state `active` or `retired` | Only `private`, only for this account, only for the listed root URLs |

Key resolution, in order:
1. `keyId` found among Grafana keys → Grafana domain; account keys are not consulted.
2. Otherwise, if Plugin Hub is enabled, `keyId` found among this account's keys → account domain.
3. `keyId` present in both domains, or matching more than one account key → fail.
4. Not found → fail.

The domain comes from where the key was found, never from the manifest. The detached signature must verify against
that key in every case.

## Verification outcome

| Check | Failure result |
|---|---|
| `MANIFEST.txt` present and decodable | `unsigned` (does not load; the internal designation changes nothing) |
| Key resolves (rules above); key not `revoked` | `invalid` |
| Signature verifies over the plaintext | `invalid` |
| Account domain: `signatureType == private`, `signedByOrg == account_id` | `invalid` |
| Account domain: `rootUrls` non-empty and matches the app URL exactly | `invalid` |
| `plugin` / `version` equal `plugin.json` | `modified` |
| Every listed file exists with the listed digest | `modified` |
| No file present that is not listed | `modified` |

Only `valid` loads. The same function runs at submission, install, update and every plugin load, so a key revoked
today stops an installed plugin from loading at the next start or reload.

Hub-specific additions (submission, install, update only), using an **account-only** resolver:

| Check | When | Reason code |
|---|---|---|
| Key state is `active` | submission | `signature_key_retired` / `signature_key_revoked` |
| Archive SHA-256 equals the approved digest | install, update | `artifact_digest_mismatch` |
| Template digest equals the approved digest | install, update | `template_digest_mismatch` |
| Each asset fetched from a permitted host and equal to its `files` digest | submission, install, update | `asset_not_permitted` / `asset_mismatch` |
| Unpacked size, file count, per-file size within limits; no path or link leaves the plugin directory | submission, install, update | `artifact_too_large` / `archive_unsafe` |

## What does not grant trust

- Being listed in `internal_plugin_ids` or designated internal.
- A catalog entry existing, in any status, for a plugin found on disk.
- The submitter's claimed signature level, plugin ID or version (none are accepted as input).
- `allow_loading_unsigned_plugins` is unchanged and independent; Plugin Hub never adds to it and never needs it.
