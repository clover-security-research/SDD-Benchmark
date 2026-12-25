# Contract: Signing Commands

Both forms work offline, contact no service and need no Grafana configuration.

## Sign a build

```bash
grafana cli plugins sign ./dist \
  --private-key-file ./account-key.asc \
  --publisher acme-platform \
  --publisher-name "Acme Platform Team" \
  --root-urls https://grafana.acme.example/ \
  --assets-file ./assets.json
```

Writes `MANIFEST.txt` into the directory, using the ID and version in `plugin.json`.

## Sign an adoption manifest

```bash
grafana cli plugins sign \
  --manifest-file ./manifest.json \
  --private-key-file ./account-key.asc \
  --output ./MANIFEST.txt
```

`gpg --clearsign manifest.json` gives an equivalent result.

## Options

| Option | Notes |
|---|---|
| `--private-key-file` | Required. Armoured OpenPGP private key |
| `--publisher` | Required when signing a directory. Must match the name registered with the key |
| `--publisher-name` | Optional; defaults to `--publisher` |
| `--root-urls` | Required when signing a directory; comma-separated |
| `--signature-type` | `private` (default) or `private-glob` |
| `--assets-file` | Optional JSON array in the form given in [manifest.md](./manifest.md) |
| `--output` | Optional; `-` writes to standard output |

The key's passphrase is read from `GF_PLUGIN_SIGNING_KEY_PASSPHRASE` or an interactive prompt. It is not accepted as an option, because options are visible in process lists and CI logs.

The command exits non-zero and writes nothing when the directory has no valid `plugin.json`, contains links, or the key cannot be used.
