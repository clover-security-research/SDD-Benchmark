# Contract: Authority ↔ Member Stack Sync

Machine-to-machine protocol between an account's catalog authority and its enrolled member stacks (research R3).
Served by the authority under `/api/plugin-hub/stack-sync`. Not callable by users.

## Authentication and scope

- `Authorization: Bearer <syncToken>` — issued once at enrolment (`POST /api/plugin-hub/stacks`); the authority
  stores only its hash. The token identifies exactly one `(account_id, stack_id)`; it is not a Grafana API token,
  carries no RBAC permissions, and is accepted on these three routes only.
- Member → authority over HTTPS only, to the host in `[plugin_hub] catalog_url`. No redirects are followed.
- A removed stack's token is refused with 401. An unknown token and a token for another account are
  indistinguishable to the caller.
- All routes answer 404 when the authority's feature gate is closed.

## `GET /stack-sync/snapshot?since=<cursor>`

Returns what a member needs to verify and decide locally. Contains no template secret values and no private keys.

```json
{
  "cursor": "opaque",
  "accountId": "acme",
  "entries": [
    {
      "uid": "…", "pluginId": "acme-orders-datasource", "version": "1.4.0",
      "status": "approved",
      "artifactUrl": "https://artifacts.acme.example/orders-1.4.0.zip",
      "artifactSha256": "…", "templateDigest": "…|null",
      "pluginType": "datasource", "hasBackend": true,
      "signingKeyFingerprint": "…", "approvedAt": "…", "revokedAt": null,
      "template": { "name": "…", "url": "…", "jsonData": {}, "secureFields": {"apiKey": true} }
    }
  ],
  "keys": [ { "fingerprint": "…", "keyId": "…", "publicKey": "…", "state": "active|retired|revoked" } ],
  "hosts": [ { "host": "artifacts.acme.example", "port": 443, "internal": false } ],
  "internalPluginIds": ["acme-orders-datasource"]
}
```

Rules:
- Only `approved` and `revoked` entries are sent; `submitted` entries never leave the authority.
- `since` returns changes after the cursor; without it, the full state. Members replace their replicated rows
  transactionally.
- The member applies key state changes before anything else in the same sync, so a revoked key stops verifying
  before any install decision is made from that snapshot.
- Hosts in the snapshot are the account's registered hosts; a member adds its own `artifact_store_url` and
  `allowed_hosts` from local configuration.

## `POST /stack-sync/leases`

Requests permission to install one entry now. This is the per-account rate limit of FR-025.

Request: `{ "entryUid": "…", "trigger": "manual|auto_provision|update" }`

Responses:
- `200` — `{ "leaseId": "…", "expiresAt": "…", "artifactSha256": "…", "templateDigest": "…", "sealedTemplateSecrets": "<base64>|null" }`
  - `sealedTemplateSecrets` is the entry's secret map sealed (`nacl/box`, anonymous sender) to the sealing public
    key registered for this stack. Only that stack's private key opens it. Present only when the entry has a
    template.
- `409` — entry is not `approved` (reason `entry_not_approved`).
- `429` with `Retry-After` — the account already has `max_concurrent_installs` live leases (reason `rate_limited`).

A lease does not replace local verification: the member still fetches from a permitted source, compares the digest
with `artifactSha256`, verifies signature and files, and re-checks the entry status in its latest snapshot before
the swap.

## `POST /stack-sync/reports`

Reports outcomes and current state; closes leases.

```json
{
  "leases": [ { "leaseId": "…", "outcome": "installed|failed", "reason": "artifact_digest_mismatch|null" } ],
  "stack": { "autoProvision": true, "rootUrl": "https://stack-a.acme.example/" },
  "installations": [ { "pluginId": "…", "version": "…", "entryUid": "…", "pinnedVersion": null, "origin": "update", "lastErrorCode": null } ],
  "events": [ { "createdAt": "…", "action": "install", "actor": "user:…", "pluginId": "…", "version": "…", "outcome": "success", "reason": null } ]
}
```

Rules:
- The authority records each event with the reporting stack's ID; it ignores any `stackId` or `accountId` in the
  body.
- Reports are idempotent per `leaseId` and per event `(stackId, createdAt, action, pluginId, version)`.
- Unreported leases expire after 10 minutes and are recorded as `expired`.
- Report payloads never contain template values, artifact content or fetch error text — reason codes only.

## Timing

| Item | Default | Setting |
|---|---|---|
| Snapshot poll | 60 s ± 20% jitter | `sync_interval` |
| Lease TTL | 10 min | fixed |
| Concurrent leases per account | 10 | `max_concurrent_installs` (authority) |
| Snapshot considered stale | 3 missed polls | derived |

## Failure behaviour

| Situation | Member behaviour |
|---|---|
| Authority unreachable | Keep last snapshot and keyring; no new installs or updates; installed plugins keep running; `snapshotStale: true` shown to stack admins |
| Lease refused (429) | Retry after `Retry-After`, with jitter; record nothing as failed |
| Entry revoked between lease and swap | Abort, leave previous version running, report `failed` / `entry_not_approved` |
| Sealed secrets cannot be opened | Abort install of that entry, report `failed` / `template_digest_mismatch` |
