# HTTP Contracts: Support Center

All authenticated routes live under existing `/api/support-bundles`. Org-aware behavior applies when `supportCenter` is on; otherwise behavior is unchanged. Errors use the standard Grafana `{message}` body.

## Bundles (authenticated)
| Method | Path | Permission | Notes |
|---|---|---|---|
| GET | `/api/support-bundles` | `support.bundles:read` | Org admin: current org's `scope=org` bundles. Grafana Admin with `?scope=instance` (or server-admin page): all. Adds `orgId`, `scope`, `shareStatus {active:int}`, `size`. |
| POST | `/api/support-bundles` | `support.bundles:create` | Body `{"collectors":[...], "connectivity":{"endpoints":["https://..."],"dataSources":["uid"]}?, "scope":"org"\|"instance"?}`. Legacy body unchanged. 201 returns bundle incl. `orgId`, `scope`. 400 for >max endpoints / non-http(s). 403 for `scope=instance` without Grafana Admin. |
| GET | `/api/support-bundles/:uid` | read | Download (unchanged path). Cross-org/instance access from org context ⇒ 403/404. |
| DELETE | `/api/support-bundles/:uid` | delete | Revokes links. |
| GET | `/api/support-bundles/collectors` | create | Filtered by caller scope. |
| GET | `/api/support-bundles/:uid/files` | read | 409 if encrypted. Returns `[{path,size,type}]`. |
| GET | `/api/support-bundles/:uid/files/*path` | read | Text/plain, nosniff, capped size. |

## Share links (authenticated)
| Method | Path | Permission | Notes |
|---|---|---|---|
| POST | `/api/support-bundles/:uid/shares` | `support.bundles:share` | Body `{label?}`. 201 `{id,label,url,expiresAt}`; `url` returned only here. 409 if 3 active; 409 if encrypted/incomplete; 404 if links disabled. |
| GET | `/api/support-bundles/:uid/shares` | read | `[{id,label,createdAt,expiresAt,downloadCount,lastDownloadAt,state}]` — no token/URL. |
| DELETE | `/api/support-bundles/:uid/shares/:id` | share | Immediate revoke. |

## Public share access (no authentication)
| Method | Path | Notes |
|---|---|---|
| GET | `/api/support-bundles/shared/:token/files` | Same shape as authenticated files list. |
| GET | `/api/support-bundles/shared/:token/files/*path` | Same as authenticated file view. |
| GET | `/api/support-bundles/shared/:token/download` | Archive; increments counters. |
| (page) | `/support/shared/:token` | SPA route, no login. |

Every failure (unknown, revoked, expired, bundle gone, disabled, malformed): identical `404 {"message":"link not available"}`; repeated failures per IP ⇒ `429`. Token never logged.

## Publishers (authenticated)
| Method | Path | Permission |
|---|---|---|
| GET | `/api/support-bundles/publishers` | read — lists built-in, instance, org (type, keyId, displayName) |
| POST | `/api/support-bundles/publishers` | `support.bundles.publishers:write` — `{displayName, publicKey}` ⇒ `{keyId,...}`; 409 on id collision/shadowing |
| DELETE | `/api/support-bundles/publishers/:keyId` | publishers:write (org rows only) |

## Recipes (authenticated)
| Method | Path | Permission | Notes |
|---|---|---|---|
| POST | `/api/support-bundles/recipes/verify` | create | Body: recipe JSON. 200 `{verified, publisher{name,type,keyId}, steps:[{type,summary}], requiresServerAdmin}`; 422 `{reason: unknown_publisher\|bad_signature\|expired\|malformed\|unsupported_step}`. |
| POST | `/api/support-bundles/recipes/apply` | create | Same body; re-verifies. 201 run. `log_level` steps from org-level publishers in org context ⇒ 403 `requires_server_admin`. |
| GET | `/api/support-bundles/recipes/runs[/:uid]` | read | Run status with per-step countdown. |
| POST | `/api/support-bundles/recipes/runs/:uid/stop` | create | Stop now; restores levels. |

## Configuration contract (`[support_bundles]`)
`org_bundles_enabled=true`, `share_links_enabled=true`, `share_link_ttl=168h`, `log_excerpt_lines=2000`, `max_additional_endpoints=10`, `additional_publisher_keys=""`, `connectivity_block_private=false`, `connectivity_allowed_cidrs=""`; existing `enabled`, `server_admin_only`, `public_keys` unchanged.
