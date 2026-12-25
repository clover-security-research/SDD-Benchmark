# Contract: Plugin Hub HTTP API

Base path `/api/plugin-hub`. Registered only when the `pluginHub` toggle is on and the licence allows it, otherwise the routes return 404. All requests are authenticated. The account is resolved server-side from the caller's org, and an account ID is never accepted from the client. JSON bodies, standard Grafana error envelope `{ "message": "...", "traceID": "..." }`. Secret values never appear in any response.

## Permissions
| Action | Meaning |
|--------|---------|
| `plugins.hub:submit` | submit entries |
| `plugins.hub:curate` | review, approve, revoke |
| `plugins.hub:install` | install/uninstall in the stack |
| `plugins.hub:admin` | keyring, host allowlist, settings, pin, internal list |
| (org member) | list and read the catalog |

## Catalog
| Method & path | Permission | Notes |
|---|---|---|
| `GET /entries?status=&pluginId=&origin=&page=&perPage=` | org member | merges public and private, each with `origin` (`public`/`private`) and `signatureLevel` |
| `GET /entries/{id}` | org member | includes template `settings` and `secretFieldNames` only |
| `POST /entries` | submit | body `{ pluginId, version, sourceUrl, template? }`. The server fetches the artifact, verifies it, and parses the manifest. `201` returns the entry in `submitted`. `400` invalid or unsigned, `403`, `409` duplicate or ID collision, `422` disallowed source |
| `GET /entries/{id}/review` | curate | `{ manifestSummary, files[], requestedPermissions[], diff|null, firstVersion, executesServerCode }` |
| `POST /entries/{id}/approve` | curate | `409` when the actor is the submitter and self-approval is off. Body `{ acknowledgeServerCode: bool }` is required true when `executesServerCode` |
| `POST /entries/{id}/revoke` | curate | |

`template` in `POST /entries`: `{ settings: {url, access, jsonData}, secrets: {name: value} }`. Request-only. Responses return `{ settings, secretFieldNames }`.

## Installs
| Method & path | Permission | Notes |
|---|---|---|
| `GET /installs` | org member | per-stack installs with pin state |
| `POST /installs` | install | body `{ entryId, secrets? }`. Only `approved` entries. `409` if not approved. `422` for source or root URL failures. `502` for fetch or integrity failure, leaving nothing loaded. Returns the install record |
| `DELETE /installs/{pluginId}` | install | |
| `PUT /installs/{pluginId}/pin` | admin (or install, if `allowPinByInstallers`) | body `{ version }` (approved) or `{ version: null }` to unpin |
| `PUT /installs/auto-provision` | admin | body `{ enabled }` |

## Keyring, hosts, settings (admin only)
| Method & path | Notes |
|---|---|
| `GET/POST /keys`, `POST /keys/{keyId}/retire` | POST body `{ publicKey }`. Audited |
| `GET/POST/DELETE /hosts` | POST body `{ host, allowInternal? }`. Audited |
| `GET/PUT /settings` | `allowSelfApproval`, `artifactStoreUrl`, `installRatePerMinute`, `internalPluginIds`, `allowPinByInstallers` |

## Audit
`GET /audit?action=&pluginId=&page=` requires `plugins.hub:admin`. Each event is `{ action, actor, pluginId, version, targetStack, createdAt }`.

## Error and security invariants
- Cross-account IDs return `404`, never `403`, so existence isn't disclosed.
- Rate-limited installs return `429` with `Retry-After`.
- `sourceUrl` never decides where a public entry is downloaded from. Public entries use the platform-fixed source.
