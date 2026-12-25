# Contract: Plugin Hub HTTP API (user-facing)

Base path: `/api/plugin-hub`. JSON in and out. All routes require a signed-in user and are
registered behind the Plugin Hub gate: when the toggle is off or the license is missing every
route returns `404`.

**Where** — "A" routes exist only on the catalog authority; on a member they return `404`.
"S" routes exist on every stack and always act on the stack that receives the request. No route
accepts a target stack.

**Common behaviour**

- Unknown identifiers, identifiers the caller may not see, and identifiers from another account
  all return the same `404 {"message": "Not found"}`.
- Authorization failures return `403` and write an audit event with outcome `refused`.
- Fields a caller must not set (`status`, `submittedBy`, `decidedBy`, `signatureLevel`, `origin`)
  are ignored if present in a request body.
- Secret values never appear in any response. Secret fields are reported as
  `"secureFields": {"<name>": true}`.
- Retrieval and install failures use a fixed error code set and carry no upstream detail:
  `source_not_permitted`, `artifact_unavailable`, `artifact_mismatch`, `artifact_too_large`,
  `archive_invalid`, `identifier_reserved`, `identifier_mismatch`, `signature_invalid`,
  `not_approved`, `install_capacity`, `duplicate_version`, `self_approval`.

Error body: `{"message": "<fixed text>", "code": "<code>"}`.

## Catalog

| Method & path | Where | Requires | Result |
|---------------|-------|----------|--------|
| `GET /entries` | A, S | signed in | Entry summaries. Approved entries for everyone; `?status=submitted\|revoked` and `?mine=true` return rows only to the submitter (own), curators and server admins. On a member this is a read-through of approved summaries. |
| `GET /entries/{uid}` | A, S | submitter of the entry, `plugins.catalog:curate`, `plugins:install`, or server admin | Entry detail. Others get `404` for non-approved entries and the summary for approved ones. |
| `POST /entries` | A | `plugins.catalog:submit` | `201` entry detail with `status: "submitted"`. |
| `GET /entries/{uid}/review` | A | `plugins.catalog:curate` | Review document (below). |
| `POST /entries/{uid}/approve` | A | `plugins.catalog:curate`, caller ≠ submitter | `200` entry detail. `403 self_approval` for the submitter. `409` if not `submitted`. |
| `POST /entries/{uid}/decline` | A | `plugins.catalog:curate` | Body `{reason}` (required). `200`. `409` if not `submitted`. |
| `POST /entries/{uid}/revoke` | A | `plugins.catalog:curate` | Body `{reason}` (required). `200`. `409` if not `approved`. |

There is no `PUT`, `PATCH` or `DELETE` on entries.

### `POST /entries` request

```json
{
  "pluginId": "acme-orders-datasource",
  "version": "1.4.0",
  "archiveUrl": "https://artifacts.acme.example/plugins/acme-orders-datasource-1.4.0.zip",
  "assets": [
    { "url": "https://artifacts.acme.example/plugins/orders-schema.json", "path": "static/schema.json", "sha256": "…" }
  ],
  "template": {
    "name": "Acme Orders",
    "url": "https://orders.internal.acme.example",
    "access": "proxy",
    "basicAuth": true,
    "basicAuthUser": "svc-grafana",
    "jsonData": { "tenant": "emea" },
    "secureJsonData": { "basicAuthPassword": "…" }
  }
}
```

Processing order: permission → body validation → location rules (no network) → ID reserved check
→ duplicate check → fetch → limits → hash files → `plugin.json` ID/version equals request → sign →
store. Refusal at any step stores nothing except an audit event.

### Entry summary

```json
{
  "uid": "…", "pluginId": "…", "name": "…", "description": "…", "version": "1.4.0",
  "origin": "private", "signatureLevel": "private", "status": "approved"
}
```

### Entry detail (adds)

```json
{
  "archiveUrl": "…", "archiveHost": "artifacts.acme.example", "archiveSha256": "…",
  "contentDigest": "…", "files": [{ "path": "module.js", "sha256": "…" }],
  "hasBackend": true,
  "requestedPermissions": [{ "action": "datasources:read", "scope": "datasources:*" }],
  "manifestSummary": { "type": "datasource", "grafanaDependency": ">=12.0.0", "dependencies": [] },
  "submittedBy": "…", "submittedAt": "…", "decidedBy": "…", "approvedAt": "…", "revokedAt": null,
  "statusReason": "",
  "template": {
    "name": "Acme Orders", "url": "…", "access": "proxy", "basicAuth": true,
    "basicAuthUser": "svc-grafana", "jsonData": { "tenant": "emea" },
    "secureFields": { "basicAuthPassword": true }
  }
}
```

### Review document

Entry detail plus:

```json
{
  "flags": { "hasBackend": true, "elevatedPermissions": true },
  "canApprove": false,
  "cannotApproveReason": "self_approval",
  "previous": { "uid": "…", "version": "1.3.2" },
  "diff": {
    "files": { "added": ["…"], "removed": ["…"], "changed": ["…"] },
    "permissions": { "added": [], "removed": [] },
    "templateFields": { "added": [], "removed": [], "secureAdded": [], "secureRemoved": [] }
  }
}
```

`previous` is `null` and `diff` is omitted for the first version of a plugin. All strings
originating from the submission are plain text; clients must render them as text.

## Stack operations

| Method & path | Where | Requires | Result |
|---------------|-------|----------|--------|
| `GET /stack` | S | `plugins:install` | `{stackId, autoProvision, isAuthority, lastReconcileAt}` |
| `PUT /stack/auto-provision` | S | `plugins:install` | Body `{enabled}`. Audited. |
| `GET /stack/installations` | S | `plugins:install` | Installations with `pinnedVersion`, `state`, `lastErrorCode`, `availableUpdate`. |
| `POST /stack/installations` | S | `plugins:install` | Body `{entryUid}` only. Installs that approved entry. `404` unknown/not visible, `409 not_approved`, `409` already installed at that version, `429 install_capacity`. Installing a version lower than the installed one also sets a pin to it. |
| `DELETE /stack/installations/{pluginId}` | S | `plugins:install` | Uninstalls a Plugin Hub installation. |
| `PUT /stack/installations/{pluginId}/pin` | S | `plugins:install` | Body `{version}`; the version must be an approved entry; installs it if it is not the installed one. |
| `DELETE /stack/installations/{pluginId}/pin` | S | `plugins:install` | Removes the pin. |
| `POST /stack/datasources/{uid}/detach-template` | S | `datasources:write` on the data source | Clears template-supplied secrets and removes the binding. |
| `POST /stack/adoptions` | S | server admin | Body `{pluginId}`. Adopts the unsigned build of a designated plugin present on this stack. |

Request bodies for install and pin contain no URL field; any extra field is ignored.

Existing endpoints, changed behaviour only when the gate is open:

- `POST /api/plugins/{pluginId}/install` and `/uninstall`: `409` when `pluginId` has a Plugin Hub
  installation on this stack (origin never changes through the public path).
- `PUT /api/datasources/uid/{uid}` and equivalents: `409` with code `template_locked` when the
  change touches a locked setting of a template-bound data source.

## Account administration (authority, server admin only)

| Method & path | Result |
|---------------|--------|
| `GET /admin/keys` | `[{keyId, state, level, createdAt, retiredAt, publicKey}]` — never private material. |
| `POST /admin/keys` | Generates a key; starts background re-signing of approved entries. |
| `GET /admin/keys/{keyId}/retirement-impact` | Installations still depending only on this key. |
| `POST /admin/keys/{keyId}/retire` | Body `{confirm: true}`; without it returns the impact list and `409`. |
| `GET /admin/allowed-hosts` | Configured (read-only) and registered hosts; credentials shown as `hasCredentials`. |
| `POST /admin/allowed-hosts` | Body `{host}` — exact host, optional port; no scheme, path, wildcard or userinfo. |
| `DELETE /admin/allowed-hosts/{host}` | |
| `PUT /admin/artifact-store` | Body `{host, authType, user, secret}`; secret is write-only. |
| `GET` / `POST` / `DELETE /admin/internal-plugins[/{pluginId}]` | Designation list. |
| `GET` / `PUT /admin/policy` | `{allowMajorUpdates}` |
| `GET /admin/stacks` | Registered stacks with `lastSeenAt`, `autoProvision`. |
| `POST /admin/stacks` | Body `{stackId, name, appUrl}` → `{token}` shown once. |
| `DELETE /admin/stacks/{stackId}` | Invalidates the credential. |
| `GET /admin/audit` | Paged audit events, filter by action, plugin, stack, outcome, time. |
