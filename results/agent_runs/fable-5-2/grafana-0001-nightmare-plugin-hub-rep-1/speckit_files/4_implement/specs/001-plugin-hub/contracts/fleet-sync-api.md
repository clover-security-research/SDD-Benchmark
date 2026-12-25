# Contract: Authority ⇄ Stack API (machine-to-machine)

Served by the catalog authority under `/api/plugin-hub/fleet`. Called only by member stacks; the
authority never calls a stack. In Go this is the HTTP implementation of `catalog.Client`; the
authority's own stack uses the in-process implementation of the same interface.

## Authentication

- `Authorization: Bearer <stack credential>` — the value issued once by `POST /admin/stacks`.
  The authority stores only a hash and resolves it to a `stackId`. User sessions, API keys and
  service-account tokens are **not** accepted on these routes.
- HTTPS only. The member refuses a `catalog_url` that is not `https` and does not follow redirects
  from the authority.
- An unknown, removed or malformed credential returns `404`, the same as a route that does not
  exist.
- The `stackId` always comes from the credential, never from the path or body.

## Endpoints

| Method & path | Purpose | Response |
|---------------|---------|----------|
| `GET /sync` | Everything a stack needs to verify and reconcile. Supports `If-None-Match`. | See below. |
| `POST /leases` | Body `{entryUid}`. Reserve an install slot for an approved entry. | `201` lease document, `409 not_approved`, `429 install_capacity`. |
| `DELETE /leases/{uid}` | Release the slot (success or failure). | `204` |
| `POST /report` | Installations, auto-provisioning state and audit events from the stack. | `204` |
| `POST /adoptions` | Body `{pluginId, version, files{path: sha256}, requestedBy}`. Accepted only for designated plugin IDs. | `201` `{entryUid, manifest}` |

### `GET /sync` response

```json
{
  "etag": "…",
  "policy": { "allowMajorUpdates": false },
  "allowedHosts": ["artifacts.acme.example"],
  "keys": [{ "keyId": "…", "publicKey": "-----BEGIN PGP PUBLIC KEY BLOCK-----…", "state": "active" }],
  "approved": [
    {
      "entryUid": "…", "pluginId": "…", "version": "1.4.0",
      "contentDigest": "…", "archiveSha256": "…", "hasTemplate": true,
      "name": "…", "description": "…"
    }
  ],
  "revokedEntryUids": ["…"]
}
```

Only `active` keys are returned. Entries that are `submitted` are never included.

### Lease document (`POST /leases`)

```json
{
  "leaseUid": "…", "expiresAt": "…",
  "entry": {
    "entryUid": "…", "pluginId": "…", "version": "1.4.0",
    "archiveUrl": "…", "archiveSha256": "…", "contentDigest": "…",
    "assets": [{ "url": "…", "path": "…", "sha256": "…" }],
    "manifest": "-----BEGIN PGP SIGNED MESSAGE-----…"
  },
  "artifactStore": { "host": "…", "authType": "bearer", "secret": "…" },
  "template": {
    "name": "…", "url": "…", "access": "proxy", "jsonData": {},
    "secureJsonData": { "basicAuthPassword": "…" }
  }
}
```

- This is the only response in the system that carries secret values. It is returned only to an
  authenticated stack credential, only for an approved entry, and only together with a lease.
- The stack re-validates `archiveUrl` and every asset URL against the allowed-host rules itself
  before fetching; it does not rely on the authority having done so. The allowed-host list is
  included in `/sync` under `allowedHosts` for that purpose.
- The stack must not log or persist the lease document; template secrets go directly into the
  data source's encrypted secure JSON, the artifact-store secret is held in memory for the fetch.
- The `manifest` returned is signed by a currently active key with `rootUrls` that include the
  calling stack's registered `appUrl`.

### `POST /report` request

```json
{
  "autoProvision": true,
  "installations": [
    { "pluginId": "…", "version": "…", "entryUid": "…", "manifestKeyId": "…", "pinned": false, "source": "update" }
  ],
  "auditEvents": [
    { "occurredAt": "…", "actor": "…", "action": "install", "pluginId": "…", "version": "…", "outcome": "success", "reasonCode": "" }
  ]
}
```

The authority stamps `stackId` from the credential on every reported row and event.

## Failure behaviour

- Authority unreachable: the stack keeps its last approved index and keyring, performs no new
  installs or updates, and retries at the next reconciliation. Already-installed, still-verifying
  plugins keep running.
- First start with no index ever synced: privately signed plugins do not load.
