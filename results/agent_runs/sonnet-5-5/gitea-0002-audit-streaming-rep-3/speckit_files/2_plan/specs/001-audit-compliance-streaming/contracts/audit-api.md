# Contract: Audit REST API and Web Endpoints

All endpoints exist only when `[audit] COMPLIANCE = true`; otherwise 404. Auth: normal API auth. Token scopes: `read:admin`/`write:admin` for site endpoints, `read:organization`/`write:organization` for org endpoints. Swagger docs go on the structs in `modules/structs/audit.go`.

## Event object (JSON)
```json
{"seq":1042,"time":"2026-12-24T10:00:00Z","action":"repo.visibility.change",
 "actor":{"id":2,"name":"user2","service_account":false},"actor_credential":"access-token:7",
 "target":{"type":"repository","id":5,"name":"org3/repo3"},"org_id":3,"outcome":"success",
 "origin":"api","ip_address":"203.0.113.9","message":"...",
 "context":{"old":"private","new":"public"},"hash":"…","prev_hash":"…"}
```
Values are already redacted (`***`) and sanitized.

## Query
`GET /api/v1/admin/audit/events` (site admin) and `GET /api/v1/orgs/{org}/audit/events` (org owner/admin).

Query params: `since`, `until` (RFC 3339), `actor` (username), `action` (exact or `prefix:`), `target_type`, `target`, `scope` (`instance` or `org:<name>`, admin endpoint only), `after` (seq cursor), `limit` (1–100, default 50).

Responses: `200 {"events":[...],"next":<seq|null>}`; `401`; `403` for non-admins, org admins asking for another scope, or `scope=instance` on the org endpoint. Org endpoint always forces `org_id` to the path org. `422` for malformed filters.

## Export
`GET /api/v1/admin/audit/export` and `GET /api/v1/orgs/{org}/audit/export`: same filters and authorization, `Content-Type: application/x-ndjson`, one event per line, streamed by keyset pages; `X-Total-Count` header.

## Validate chain
`POST /api/v1/admin/audit/validate` → `200 {"valid":true,"checked":N}` or `{"valid":false,"first_broken_seq":S,"reason":"hash_mismatch|prev_mismatch|gap"}`. Site admin only; recorded as `audit.validate`.

## Settings (site admin)
- `GET|PUT /api/v1/admin/audit/retention` body `{"days":365,"confirm":true}`; `confirm` required when lowering; `422` below minimum.
- `GET|POST /api/v1/admin/audit/holds`, `POST /api/v1/admin/audit/holds/{id}/lift`; body `{"org":"name"|"user":"name"|"from":..,"to":..,"reason":".."}`; no delete.
- `GET|PUT /api/v1/admin/audit/sensitive-fields` body `{"fields":["x"]}` (add-only; removals of built-ins ignored, removals of added ones allowed).
- `GET|POST /api/v1/admin/audit/destinations`, `GET|PATCH|DELETE .../destinations/{id}`, `POST .../destinations/{id}/test`.
- `GET|PUT|DELETE /api/v1/orgs/{org}/audit/destination` (single org destination).
- Service account flag: `PATCH /api/v1/admin/users/{username}` gains `service_account` (bool).

Destination object: `{"id","org_id","type","url","auth_type","has_credential":true,"enabled","status","last_success","last_error"}`; request may carry `credential` (write-only). Credential is never returned.

There is deliberately no PUT/PATCH/DELETE/POST on events.

## Web pages
- `/-/admin/audit` (tabs: events, destinations, retention & holds, sensitive fields, integrity) and `/org/{org}/settings/audit` (events, destination). Same authorization as the API; existing `/-/admin/monitor/audit_logs` remains for the flag-off case. Forms POST with CSRF; retention shortening needs a confirm checkbox.
