# Contract: Audit REST API

All routes under `/api/v1`, 404 when `[audit] COMPLIANCE` is off, 401 anonymous, 403 insufficient role. Token scopes: `read:admin`/`write:admin` for site routes, `read:organization`/`write:organization` for org routes. Documented via swagger (`make generate-swagger`).

## Query / export
| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/admin/audit` | site admin | filters: `since`,`until` (RFC3339), `actor`, `action`, `target`, `scope` (`system`,`org:<name>`); `page`,`limit`; headers `X-Total-Count`, Link |
| GET | `/admin/audit/export` | site admin | same filters; `application/x-ndjson`, streamed |
| GET | `/orgs/{org}/audit` | org owner/admin (or site admin) | scope forced to the org; `scope` can only narrow |
| GET | `/orgs/{org}/audit/export` | same | NDJSON |

Event JSON: `id, time, action, actor{id,name,type}, credential_type, impersonator, scope{type,id,name}, target, ip, origin, message, context{params, changes{field:{old,new}}}, hash?` — all values redacted (`***`).

## Site management (site admin only)
| Method | Path | Body / result |
|---|---|---|
| GET/POST | `/admin/audit/destinations` | list / create `{format,url,credential?,headers?,enabled}` |
| PATCH/DELETE | `/admin/audit/destinations/{id}` | edit / remove (credential write-only; response has `has_credential`) |
| POST | `/admin/audit/destinations/{id}/test` | run health probe |
| GET/PUT | `/admin/audit/retention` | `{days}` (0 = never purge) |
| GET/POST | `/admin/audit/holds` | `{scope_type,org|user,from,to,reason}` |
| DELETE | `/admin/audit/holds/{id}` | lift (keeps record) |
| GET/PUT | `/admin/audit/sensitive-fields` | `{extra:[...]}`; response also shows read-only `builtin` |
| POST | `/admin/audit/verify` | `{expected_head?}` → `{valid, first_broken_seq?, reason?, head}` |

## Org management (org owner/admin)
`GET/PUT/DELETE /orgs/{org}/audit/destination` — single destination, same schema, events limited to the org.

## Errors
400 invalid input (incl. network-policy or non-TLS URL, with generic message), 403, 404, 409 (second org destination). No route edits or deletes an individual event.

Web pages: `/-/admin/audit` (+ settings subpages) and `/org/{org}/settings/audit`, same permission checks, using the same service layer.
