# Contract: Signing, Verification and Fetch Rules

This contract defines the behavior that loading, installing and submitting must follow. These rules are the security core (SC-005, SC-007) and the main input to the pre-GA AppSec review.

## 1. Manifest format

The manifest uses the existing v2 `MANIFEST.txt` format: an OpenPGP clearsigned JSON document, parsed by `pkg/plugins/manager/signature`. No new format is introduced.

```json
{
  "manifestVersion": "2.0.0",
  "signatureType": "private",
  "signedByOrg": "acme",
  "signedByOrgName": "ACME Corp",
  "plugin": "acme-internal-datasource",
  "version": "1.1.0",
  "time": 1764400000000,
  "keyId": "acme-2026",
  "rootUrls": ["https://acme.grafana.net/", "https://grafana.acme.internal/"],
  "files": { "plugin.json": "<sha256>", "module.js": "<sha256>" }
}
```

## 2. Trust root selection

Verification is evaluated for every load, every install, every update, and every reconcile cycle.

| Plugin source | `signatureType` | Key lookup | Other requirements |
|---|---|---|---|
| Hub source (`[plugin_hub] install_path`) | `grafana`, `commercial`, `community` | **Grafana public keyring only** (`keyretriever.Service`) | Existing rules |
| Hub source | `private` | **Account keyring only**. The key must be `active` or `retired`. A `revoked` key counts as not found. | `rootUrls` is non-empty and one of its entries exactly matches `app_url` |
| Hub source | `private-glob`, unsigned, unknown | — | **Always refused** |
| Any non-Hub source | any | Unchanged: the existing Grafana keyring. The account keyring is **never** consulted. | Unchanged |

Requirements for the Hub source:

- The Hub source ignores `allow_loading_unsigned_plugins` and the "internal" label.
- Every status other than `valid` blocks the load (FR-020).
- At submission, the key must be `active` (FR-021).

## 3. Archive acceptance (strict extract)

The archive is rejected, and nothing remains on disk, if **any** of the following is true (FR-014, FR-015):

- an entry is a symlink, or has the symlink mode bit set
- an entry name is absolute, rooted (`/`, `\`, `C:`, `\\server`), or contains a `..` segment after cleaning
- the resolved path falls outside the staging directory, checked with `os.Root`
- the total uncompressed size is greater than `max_archive_bytes`, or the entry count is greater than 10,000
- after extraction, any file is missing from manifest `files`, or any SHA-256 value differs (`MANIFEST.txt` itself is excluded)
- `plugin.json` `id` or `info.version` differs from the entry's values (a hard failure)

The order of operations is fixed: **extract to staging → verify (section 2) → swap → load**. If verification fails, the previous version is never unloaded (FR-027).

## 4. Fetch guard

Every outbound request made by Hub code paths (FR-011, FR-012, FR-013) goes through a `fetchguard.Client` built for exactly one level.

| Level | Allowed origins |
|---|---|
| public | `https://grafana.com` (download and API hosts, from configuration). Never from entry data. |
| private | The in-process account artifact store (no network), plus `AllowedSource` entries in the account namespace |

Rules:

1. Scheme must be `https`. Host and port must match exactly. If `pathPrefix` is set, the cleaned path must start with it.
2. **Every redirect hop** is re-checked against rule 1. At most 5 hops. A failed hop aborts the request before the connection is made.
3. After DNS resolution, the dialer refuses these addresses: `127.0.0.0/8`, `::1`, `0.0.0.0/8`, `::`, `169.254.0.0/16`, `fe80::/10`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10`, `fc00::/7`, and IPv4-mapped forms of these.
   - Exception: when the matched `AllowedSource` has `allowPrivateNetwork=true`, the private and loopback ranges are allowed.
   - `169.254.169.254` and `fd00:ec2::254` are **always** refused.
4. Asset prefetch runs only for entries with `status.phase=approved` that have passed verification on this stack. An unverified manifest never triggers a fetch.
5. A refused fetch produces install error `fetch_refused`, audit `verification_failure` with reason `source_not_allowed`, and no bytes are read from the host.

## 5. Signing tooling (FR-024)

```text
grafana cli plugins keygen --key-id <id> --name <org name> --out <dir>
    → <dir>/<id>.private.asc (0600, never uploaded), <dir>/<id>.public.asc

grafana cli plugins sign --key-file <private.asc> --key-id <id> \
    --root-urls https://a.example/,https://b.example/ [--signed-by-org <slug>] <plugin-dir>
    → writes <plugin-dir>/MANIFEST.txt (signatureType=private); exit 0
    → exit 1 with a message if plugin.json is missing or invalid, the key cannot sign, or the root URLs are empty or not https
```

The admin registers the public key as a `SigningKey` resource. Private keys are never accepted by any Hub API: admission rejects armored private key blocks.

## 6. Revocation and keyring changes

- `SigningKey` becomes `revoked`, or the keyring becomes empty: on the next reconcile cycle (at most `reconcile_interval` plus jitter, or immediately on the watch event), each instance re-verifies loaded Hub plugins. Plugins that fail are unloaded. `Installation.status.state=unloaded` with `lastError.code=key_revoked`. A notification and audit `verification_failure` follow (FR-022).
- `CatalogEntry` becomes `revoked`: copies at that version are unloaded. A pinned copy keeps its `Pin` and is marked `pinBroken=true`. An unpinned copy moves to the latest eligible version, if there is one (FR-030).
