# Contract: MANIFEST.txt for Plugin Hub private plugins

Plugin Hub uses the existing clearsigned (OpenPGP) `MANIFEST.txt` V2 format that
`pkg/plugins/manager/signature` parses. It adds one optional field, and Hub applies stricter
rules than the general loader.

## Signed plaintext (JSON)

```json
{
  "manifestVersion": "2.0.0",
  "signatureType": "private",
  "signedByOrg": "acme",
  "signedByOrgName": "ACME Corp",
  "rootUrls": ["https://grafana.acme.example/"],
  "plugin": "acme-snowflake-datasource",
  "version": "1.4.0",
  "time": 1795000000000,
  "keyId": "7e4d0c6a3b2f1e09",
  "files": {
    "plugin.json": "<sha256>",
    "module.js": "<sha256>",
    "gpx_snowflake_linux_amd64": "<sha256>"
  },
  "externalAssets": [
    { "url": "https://cdn.acme.example/snowflake/1.4.0/module.js.map", "sha256": "<sha256>", "path": "assets/module.js.map" }
  ]
}
```

## Hub-specific rules (these add to what the general loader checks)

| Rule | Spec |
|---|---|
| `signatureType` MUST be `private`. Anything else, including `private-glob`, is rejected. | FR-013, FR-014, US1-5 |
| `keyId` MUST name an `active` `SigningKey` in the account at submission, install, and update time. At restart, `retired` keys are also accepted. `removed` keys and grafana.com keys are never accepted. | FR-013, FR-019 |
| `rootUrls`: the stack's `AppURL` MUST match one of them. Scheme, host, and port must be equal, and the path must start with the root URL path on a `/` segment boundary. | FR-015 |
| `plugin` and `version` MUST equal `plugin.json` and the catalog entry. | FR-005 |
| Every file in the archive MUST be listed with a matching SHA-256. Unlisted or missing files are rejected. | FR-011 |
| `externalAssets[].url` MUST pass the allowed-source check. The content MUST match `sha256`. `path` MUST be relative, MUST NOT contain `..`, and MUST NOT collide with `files`. | FR-021, FR-024 |

## Compatibility

`externalAssets` is a new optional JSON field. Older Grafana versions ignore it (`json.Unmarshal`
drops unknown fields), so the general loader treats such manifests as before. A plugin that has
`externalAssets` but is installed outside Hub will not have the assets fetched. This is expected:
external assets are a Hub-only feature.

## Signing paths

1. **Imported key (recommended)**: the author signs in CI with the account private key held
   there or in an HSM, using standard OpenPGP clearsign over the JSON above.
2. **Generated key**: the author calls
   `POST signingkeys/{name}/sign` with `{ "manifest": <plaintext JSON> }` and writes the returned
   clearsigned text to `MANIFEST.txt`. The server validates the JSON shape and refuses any
   `signatureType` other than `private`.
