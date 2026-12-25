# Contract: Plugin Manifest

Hub uses the existing v2 `MANIFEST.txt`: JSON in an OpenPGP clear-signed document. One optional field, `assets`, is added.

```json
{
  "manifestVersion": "2.0.0",
  "signatureType": "private",
  "signedByOrg": "acme-platform",
  "signedByOrgName": "Acme Platform Team",
  "rootUrls": ["https://grafana.acme.example/"],
  "plugin": "acme-orders-datasource",
  "version": "1.4.0",
  "time": 1798156800000,
  "keyId": "0123456789abcdef",
  "files": { "plugin.json": "<sha256>", "module.js": "<sha256>" },
  "assets": [
    { "path": "vendor/map.js",
      "url": "https://artifacts.acme.example/assets/map-3.1.0.js",
      "sha256": "<sha256>" }
  ]
}
```

## Rules for account plugins

| Field | Rule |
|---|---|
| Whole file | Exactly one clear-signed block, with nothing before or after it |
| `manifestVersion` | Starts with `2.` |
| `signatureType` | `private` or `private-glob` |
| `signedByOrg` | Equals the publisher recorded for the signing key |
| `keyId` | Matches a key in this account, and the signature verifies with that key |
| `rootUrls` | At least one. Compared with the stack's `root_url` using the existing matching rules |
| `plugin`, `version` | Equal the values in `plugin.json` and the request |
| `files` | Covers every file in the archive except `MANIFEST.txt`; every listed file exists and matches |
| `assets[].path` | Relative, inside the plugin directory, not `plugin.json` or `MANIFEST.txt`, and not also in `files` |
| `assets[].url` | HTTPS on a registered host |
| `assets[].sha256` | Required, lower-case hexadecimal |

## Rules for public plugins

The signature must verify with one of Grafana's keys, and `signatureType` must be `grafana`, `commercial` or `community`. `assets` is refused.

## Archive layout

A ZIP with one top-level directory holding the plugin, or the plugin files at the root. It must contain no links, devices, absolute paths, `..` components or duplicate names, including names that differ only in letter case.

## Compatibility

Versions of Grafana without Hub ignore `assets`. A plugin that uses it would load there without those files, so authors should use Hub to distribute it.
