# Contract: Plugin Manifest and Signing Tool

## Manifest

The existing format is kept: `MANIFEST.txt` is an OpenPGP clear-signed JSON document, `manifestVersion` `2.x`, with SHA-256 checksums. One optional field is added.

```json
{
  "manifestVersion": "2.0.0",
  "signatureType": "private",
  "signedByOrg": "acme",
  "signedByOrgName": "ACME Corp",
  "rootUrls": ["https://grafana-eu.acme.example/"],
  "plugin": "acme-orders-datasource",
  "version": "1.4.0",
  "time": 1766620800000,
  "keyId": "0123456789abcdef",
  "files": {"plugin.json": "<sha256>", "module.js": "<sha256>"},
  "assets": [{
    "path": "img/map.json",
    "url": "https://assets.acme.example/orders/map.json",
    "sha256": "<sha256>"
  }]
}
```

- `private`: at least one `rootUrls` value must equal the stack's `root_url`. `private-glob`: values may be patterns, such as `https://*.grafana.acme.example/`, with today's matching rules.
- `assets` is used only for plugins installed through Hub. Other plugins ignore it, as they do now.
- `signedByOrg` is chosen by the signer. Hub displays the verified key next to it and does not base trust on it.

## Archive

A zip file with one top-level directory containing `plugin.json` and `MANIFEST.txt`. Not allowed: links, special files, absolute or escaping names, duplicate or case-colliding names, or files missing from the manifest.

## Signing tool

```text
grafana cli plugins sign --plugin-dir <dir> --key <armored private key file>
    --signature-type private|private-glob --root-urls <url>[,<url>…]
    --org <slug> --org-name <name>
    [--assets <json file>] [--passphrase-file <file>]
```

| Behaviour | Detail |
|---|---|
| Network | None |
| Grafana configuration or database | Not needed |
| Changes | Writes `MANIFEST.txt` only. All other files stay as they are |
| Passphrase | Prompted, or read from `--passphrase-file`. Never accepted as an argument, because arguments are visible to other processes |
| Refuses | Missing or invalid `plugin.json`, a non-canonical version, links, an empty `--root-urls`, a weak or expiring key |
| Assets | Copied from the JSON file, which must already include checksums. The tool does not download them |
| Exit code | `0` on success, otherwise non-zero with a message on standard error |
| Output | Key ID, number of files, manifest path |

Keys are created with standard OpenPGP tools. The private key never leaves the customer. The guide covers key creation, signing in CI, rotation, and removal of entries from `allow_loading_unsigned_plugins` after moving a plugin into Hub.
