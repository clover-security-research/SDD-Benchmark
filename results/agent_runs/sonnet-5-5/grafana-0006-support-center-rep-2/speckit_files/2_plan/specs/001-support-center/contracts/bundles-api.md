# Contract: Bundles API (`/api/support-bundles`)

Paths and permission semantics are unchanged (FR-008). Only the additions below are new. With `supportCenter` off, behaviour is exactly as today.

## Common rules
- Org users (non-server-admin) only ever see bundles whose `orgId` equals their current org. A bundle from another org or an instance-wide bundle returns `404`, as if absent.
- Server admins (when `server_admin_only=true`) see and manage all bundles, instance-wide and org-scoped.

## GET `/api/support-bundles`
Returns an array of bundles, newest first. Each item:
```json
{"uid":"…","state":"complete","creator":"dana","createdAt":1766000000,"expiresAt":1766259200,
 "orgId":1,"scope":"org","size":48211,"encrypted":false,"shares":[{"id":"…","label":"Grafana Labs","createdAt":0,"expiresAt":0,"downloadCount":0,"lastDownloadAt":null}]}
```
`tarBytes` is never included. Pre-existing bundles return `orgId:0, scope:"instance"`.

## POST `/api/support-bundles`  (perm: `support.bundles:create`)
Request (the old format `{"collectors":[…]}` still works):
```json
{"collectors":["connectivity","plugins"],
 "connectivity":{"datasources":["uid1"],"endpoints":["https://idp.example.com/.well-known/openid-configuration"]}}
```
- Org callers create `scope:"org"` for their current org. Instance-wide creation requires server admin (query `?scope=instance`, default for server admins posting from the server admin page).
- Org callers asking for an instance-wide collector get `400`.
- `endpoints`: at most 10, only `http`/`https`. Otherwise `400` with a clear message.
- Always-included collectors are added automatically.
- `201` returns the bundle (with `orgId`, `scope`).

## GET `/api/support-bundles/collectors`
Query `scope=org|instance` (default derived from caller). Each collector gains `"scope"` and `"alwaysIncluded"`. Org callers only get org collectors plus always-included.

## GET `/api/support-bundles/:uid`
Archive download, unchanged. `404` for out-of-scope.

## GET `/api/support-bundles/:uid/files` and `/files/*path`  (perm: read)  — new
List files and return one file as `text/plain` (JSON and logs) or JSON for recordings. `409` when `encrypted`.

## POST `/api/support-bundles/:uid/shares`  (perm: `support.bundles:share`) — see [share-api.md](./share-api.md)
## DELETE `/api/support-bundles/:uid`
Unchanged. Revokes all links. `409` while pending, as today.

## Errors
`400` validation, `403` missing permission, `404` not found or out of scope, `409` state conflict, `500`.
