# HTTP API Contract

Base: `/api/support-bundles`. All authenticated routes require a session/token. Existing request/response shapes remain valid; additions are additive.

## Authenticated

| Method & path | Permission | Notes |
|---|---|---|
| `GET /` | `support.bundles:read` | Org admin: current org bundles, newest first. Grafana Admin: `?scope=instance|org|all` (default all). Item: `uid,state,creator,orgId,scope,createdAt,expiresAt,size,encrypted,shares:[{uid,label,createdAt,expiresAt,downloadCount,lastDownloadAt}]`. |
| `POST /` | `support.bundles:create` | Body `{"collectors":[...],"endpoints":[...]?, "scope":"org|instance"?}`. Default scope: `org` for org page callers, `instance` when a Grafana Admin posts without scope (legacy). Instance scope requires Grafana Admin. Response `201` adds `orgId`, `scope`. `400` for >max endpoints / non-http(s) URL with message. |
| `GET /collectors` | create | `?scope=org|instance`; returns collectors with `scope`, filtered by caller. |
| `GET /:uid` | read | Download tar(.gz/.age). Unchanged path. 404 for other org/instance bundle. |
| `DELETE /:uid` | delete | Revokes all links. |
| `GET /:uid/files` | read | File list `[{path,size,type}]`; 409 if encrypted/not complete. |
| `GET /:uid/files/*path` | read | Raw file (text/plain, nosniff). |
| `GET /:uid/shares` | read | |
| `POST /:uid/shares` | `support.bundles:share` | `{label?}` → `201 {uid,url,token}`; `url` returned only here. `409` at 3 active; `403` when `share_links_enabled=false`. |
| `DELETE /:uid/shares/:shareUid` | share | Immediate revoke. |
| `GET /publishers` | read | Merged built-in/instance/org list `{keyId,name,kind,removable}`. |
| `POST /publishers` | `support.publishers:write` | `{name,publicKey}` → `201`; `409` generic conflict on key ID collision. |
| `DELETE /publishers/:keyId` | publishers:write | Only org-kind in caller's org. |
| `POST /recipes/verify` | `support.bundles:create` | `{recipe}` → `{valid, reason?, publisher?, steps:[{summary}], alreadyApplied, requiresServerAdmin}`; reasons: `tampered|unknown_publisher|bad_signature|expired|invalid_step|not_allowed`. |
| `POST /recipes/apply` | create (+ rule FR-026) | `{recipe, confirmReapply?}` → `201 {runUid}`. |
| `GET /recipes/runs[/:uid]` | read | Status card data: steps, countdowns (`endsAt`), active overrides, bundle uid, share URL. |
| `POST /recipes/runs/:uid/stop` | apply permission | Restores all levels. |

UI pages (served by `Index`): `/org/support`, `/org/support/create`, `/admin/support`, `/admin/support/create`; legacy `/support-bundles*` redirect.

## Public (no session)

| Method & path | Notes |
|---|---|
| `GET /shared/:token` | `{files:[{path,size,type}]}` |
| `GET /shared/:token/files/*path` | Raw file content, inert. |
| `GET /shared/:token/download` | Archive; increments `download_count`, `last_download_at`; never changes expiry. |
| SPA page `GET /support/shared/:token` | Index shell, `noindex`. |

Behaviour: unknown, revoked, expired, deleted or encrypted → identical `404` JSON body `{"message":"Not found"}`; exceeding per-IP rate → `429`. Headers: `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: frame-ancestors 'none'`; no `Set-Cookie`. Response bodies never include org, creator or bundle metadata beyond files.

## Bundle archive layout
`basic.json`, `server-log.txt`, `connectivity/<datasource-uid>.har`, `connectivity/endpoints.har`, `connectivity/summary.json`, existing collector files unchanged.

## Configuration
`[support_bundles]`: `org_bundles_enabled`, `share_links_enabled`, `share_link_ttl`, `server_log_lines`, `connectivity_max_endpoints`, `recipe_publisher_keys`, `org_log_level_recipes_enabled`, `connectivity_allow_hosts`; feature toggle `supportCenter`.

## Metrics
`grafana_support_bundle_duration_seconds{scope}` (histogram), `grafana_support_share_downloads_total` (counter). No org/user/token labels.
