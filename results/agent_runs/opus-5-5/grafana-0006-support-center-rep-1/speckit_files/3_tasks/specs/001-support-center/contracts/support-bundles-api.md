# Contract: Support bundles HTTP API (authenticated)

Base: `/api/support-bundles` (existing). All routes need a signed-in user. Toggle off means exactly today's behaviour
(the routes marked **new** do not exist).

## Common rules

- **Scope selection**: `?scope=org|instance` on list, collectors and create.
  - Omitted on **list**: callers with instance access get every bundle (today's behaviour). Other callers get bundles of
    the current org.
  - Omitted on **create**: callers with instance access create an `instance` bundle (today's behaviour). Other callers
    create an `org` bundle in their current org (US1-6).
  - `scope=instance` without instance access → `403`.
- **Instance access** = holds the action **and** (`server_admin_only=false` or the user is a Grafana server admin).
- **Per-bundle check** (FR-003) for every route with `:uid`. A bundle is reachable when
  `(bundle.scope=org ∧ bundle.orgId=currentOrg ∧ action held)` or instance access. Unreachable bundles return the
  **same** response as missing bundles:
  - JSON routes: `404 {"message":"support bundle not found","messageId":"support-bundles.not-found"}`
  - legacy download `GET /:uid`: `302 → /support-bundles` (unchanged, used for missing / not complete / unreachable).
- Errors: `{"message": string, "messageId": string, "details"?: {...}}` (Grafana `errutil` style).

## Endpoints

| Method & path | Action | Status | Notes |
|---|---|---|---|
| `GET /api/support-bundles[?scope=]` | `support.bundles:read` | existing | Newest first. Response `[]BundleDTO`. |
| `POST /api/support-bundles[?scope=]` | `support.bundles:create` | existing | Body `CreateBundleRequest`. `201 BundleDTO`. |
| `GET /api/support-bundles/:uid` | `support.bundles:read` | existing | Archive download (`.tar.gz` or `.tar.gz.age`). Unchanged headers. Audit `downloaded`. |
| `DELETE /api/support-bundles/:uid` | `support.bundles:delete` | existing | Revokes all share links. `200`. Pending bundle → `409` (today returns `500`; the status code changes, the message is kept). |
| `GET /api/support-bundles/collectors[?scope=]` | `support.bundles:create` | existing | `scope=org` → only org-scoped collectors plus the always-included OrgSafe ones. |
| `GET /api/support-bundles/:uid/info` | `support.bundles:read` | **new** | `BundleDTO` with `shareStatus`. |
| `GET /api/support-bundles/:uid/files` | `support.bundles:read` | **new** | `FileListDTO`. `404` if encrypted or not complete. |
| `GET /api/support-bundles/:uid/files/*` | `support.bundles:read` | **new** | One file's raw content. See [bundle-files.md](./bundle-files.md) for headers. Path traversal → `400`. |
| `GET /api/support-bundles/:uid/shares` | `support.bundles:read` | **new** | `[]ShareLinkDTO` (all, including revoked and expired from the last 30 days). |
| `POST /api/support-bundles/:uid/shares` | `support.bundles:share` | **new** | See [share-links-api.md](./share-links-api.md). |
| `DELETE /api/support-bundles/:uid/shares/:shareUid` | `support.bundles:share` | **new** | Revoke. `200`. |
| `GET /api/support-bundles/datasources` | `support.bundles:create` | **new** | Data sources of the current org (`uid`, `name`, `type`, `checkable`, `reason?`) for the connectivity picker. |

Page routes (Index): existing `/support-bundles` and `/support-bundles/create` stay. New: `/admin/support`,
`/admin/support/*` (org, needs read or create in the current org); `/admin/server/support`,
`/admin/server/support/*` (instance access); `/support-share` (anonymous, see share contract).

## Schemas

```jsonc
// CreateBundleRequest: the old shape {collectors} is still valid
{
  "collectors": ["plugins", "folder-stats", "connectivity"],   // required (may be empty)
  "connectivity": {                                             // optional; ignored unless "connectivity" is selected
    "datasourceUids": ["P1809F7CD0C75ACF3"],                    // optional; omitted/empty = all
    "endpoints": ["https://proxy.corp.example:3128", "https://idp.example.com/.well-known/openid-configuration"]
  }
}
```

Create validation errors (`400`, `messageId`):

| messageId | When |
|---|---|
| `support-bundles.collector-unknown` | unknown collector UID (toggle on only) |
| `support-bundles.collector-scope` | org bundle names an instance collector |
| `support-bundles.endpoint-limit` | more than `connectivity_max_endpoints` |
| `support-bundles.endpoint-invalid-url` | does not parse / not absolute / longer than 2048 |
| `support-bundles.endpoint-scheme` | scheme not http/https |
| `support-bundles.endpoint-userinfo` | URL contains `user:pass@` |
| `support-bundles.endpoint-forbidden-address` | IP literal in a loopback, link-local, metadata, unspecified or multicast range, or a private range not allowed for this scope |
| `support-bundles.datasource-unknown` | data source UID not in the bundle org |

`details` carries `{"index": n, "value": "<url>"}` so the form can highlight the row.

```jsonc
// BundleDTO
{
  "uid": "8c3d…",
  "state": "complete",                 // pending|complete|error|timeout
  "creator": "dana",
  "createdAt": 1765600000,
  "expiresAt": 1765859200,
  "scope": "org",                      // new; "instance" for legacy bundles
  "orgId": 3,                          // new; 0 for instance
  "collectors": ["basic","server-log","plugins","folder-stats","connectivity"], // new
  "size": 182344,                      // new; 0 while pending
  "encrypted": false,                  // new
  "recipeRunUid": null,                // new
  "failedCollectors": [],              // new
  "retainUntil": 1765859200,           // new
  "shareStatus": { "activeCount": 1 }  // new; list includes count only, /info includes links
}
```

Legacy clients ignore unknown fields. `tarBytes` is never included.

```jsonc
// FileListDTO
{
  "files": [
    {"path": "basic.json", "size": 812, "kind": "json"},
    {"path": "server.log", "size": 90211, "kind": "log"},
    {"path": "connectivity/summary.json", "size": 2311, "kind": "connectivity-summary"},
    {"path": "connectivity/datasources/P1809F7CD0C75ACF3.har", "size": 40122, "kind": "har"},
    {"path": "connectivity/endpoints.har", "size": 8122, "kind": "har"}
  ]
}
```

`kind` ∈ `json | log | text | har | connectivity-summary | binary`.

## Audit lines (FR-045)

Logger `supportbundle.audit`, level info, message `Support bundle audit`. Keys: `action`, `bundleUID`, `orgID`,
`scope`, `actor` (login, or `share link`), `shareUID`, `shareLabel`, `recipeID`, `recipeRunUID`. Never a token.
