# Contract: Stack Sync

Used between a `member` and its `hub`. Members always initiate. A Cloud control plane may implement the same contract. `standalone` calls the same Go interface in process, without HTTP.

## Authentication

- HTTPS only, with certificate verification. A private CA can be set with `hub_ca_cert_path`.
- Header `X-Grafana-Plugin-Hub-Token: <credential>`. A dedicated header is used because Grafana's authentication would treat an unknown `Authorization` bearer token as a failed login.
- The credential determines the account and the stack. Any account or stack in the body is ignored.
- Invalid and disabled credentials return the same `401`.
- User sessions and service accounts cannot call these routes, whatever their permissions. This keeps template secrets out of reach of users.

Base path: `/api/plugin-hub/sync/v1`.

## `GET /feed`

Send `If-None-Match` with the last revision; `304` means no change. The response is a full snapshot:

```json
{
  "revision": 42,
  "account": { "uid": "…", "name": "Acme", "slug": "acme" },
  "stack": { "uid": "…", "name": "prod-eu", "appUrl": "https://prod-eu.example.com/" },
  "keys": [{ "keyId": "…", "fingerprint": "…", "publicKey": "…", "state": "active" }],
  "sources": [{ "uid": "…", "kind": "store", "host": "artifacts.example.com", "port": 443, "authType": "bearer" }],
  "entries": [{ "uid": "…", "status": "approved", "revokeStop": false }],
  "revokedKeyFingerprints": []
}
```

- `entries` contains only approved and revoked entries, with the fields listed in the [data model](../data-model.md) except submitter and reviewer details.
- There are no secrets in the feed, only secret field names.
- The member applies a snapshot in one transaction. It ignores a lower revision, never returns a revoked key or entry to a trusted state, and refuses a feed whose account differs from the one it first joined.
- If the feed cannot be fetched, the last applied snapshot stays in force.

## `POST /entries/{uid}/confirm`

Called immediately before activation. Returns `200 { "approved": true, "manifestSha256": "…" }` or `409 not_approved`. If the hub cannot be reached, the member does **not** activate the version, and the current one keeps running.

## `POST /entries/{uid}/template-secrets`

Returns secret values so the member can create the data source. Allowed only for an approved entry. Every call is audited on the hub. The member keeps the values in memory until the data source is saved, and never logs or stores them elsewhere.

## `POST /sources/{uid}/credential`

Returns the artifact credential for a registered source, under the same handling rules.

## `POST /fetch-slots` and `DELETE /fetch-slots/{id}`

Claims one of the account's fetch slots. Returns `201 { "id": "…", "expiresAt": "…" }`, or `429` with `Retry-After`.

## `POST /status`

Sent after each reconcile, and at least every 5 minutes:

```json
{
  "grafanaVersion": "13.4.0",
  "platform": "linux-amd64",
  "autoProvision": true,
  "installations": [
    { "pluginId": "acme-db", "entryUid": "…", "version": "1.2.0", "state": "running", "pinned": false, "errorCode": "" }
  ]
}
```

The hub stores this only against the authenticated stack, for display. It never affects approval or trust. Unknown `errorCode` values are stored as `unknown`, and free text is not accepted.

## Compatibility

Both sides ignore unknown fields. Removing a field or changing its meaning requires `/sync/v2`, because stacks upgrade at different times.
