# Contract: Audit query, scope and export

This feature adds no API v1 routes. Reads go through the existing web routes, which gain a scope rule and an organization filter. The contract is the set of routes, parameters and access rules that tests (FR-023, SC-003) must verify on the server.

## Routes

| Route | Who | Scope |
|---|---|---|
| `GET /-/admin/monitor/audit_logs` | Site admin | Instance (all events) |
| `GET /-/admin/monitor/audit_logs/export` | Site admin | Instance |
| `GET /{org}/settings/audit_logs` | Organization owner (or site admin) | Organization |
| `GET /{org}/settings/audit_logs/export` | Organization owner (or site admin) | Organization |
| `GET /user/settings/audit_logs` | Signed-in user | User (unchanged) |
| Repository audit page | Repository admin | Repository (unchanged) |

The new export route under the organization is added with this feature. The admin export keeps its current name and format.

## Query parameters

| Parameter | Values | Notes |
|---|---|---|
| `page` | integer ≥ 1 | Paginated, `setting.UI.Admin.NoticePagingNum` per page (FR-022). |
| `from`, `to` | `YYYY-MM-DD` | Time range filter (FR-021). New; the current listing has none. |
| `actor` | username | Existing filter. An unknown name matches nothing. |
| `action` | exact action or a family prefix such as `user:impersonation` | Existing filter. |
| `target` | `repository`, `organization`, `user`, `system` plus name | New target filter (FR-021). |
| `origin` | `ui`, `api`, `cli`, `system` | Existing filter. |
| `scope` | `org` or `instance` | New. Organization routes accept only `org`. Site admin routes accept `instance` or `org`. |
| `sort` | `timestamp_asc`, `timestamp_desc` | Existing. Export always uses `timestamp_asc`. |

## Access rules (server-side)

1. **Site admin** on the admin routes: any scope, all events.
2. **Organization owner** on an organization route: `scope=org` returns only events with `organization_id` equal to that organization, including events in repositories it owns (US2.1).
3. **Organization owner** requesting `scope=instance`: HTTP **403**, no events are returned, and the refusal is not recorded as an audit event (SC-003).
4. **Organization member without admin rights**: HTTP **403** on the organization route (US2.3).
5. **Any other signed-in user** on another user's or organization's page: as today, no access to audit events through this feature.
6. **Anonymous** requests: redirected to sign-in, as for every settings page.

## Export

- Content type `application/x-ndjson; charset=utf-8`; one JSON object per line (`services/audit/export.go`, unchanged format).
- Filename `gitea-audit-log-<UTC timestamp>.jsonl` for the admin route; the organization route uses `gitea-audit-log-<org>-<timestamp>.jsonl`.
- The `X-Total-Count` header carries the total so a client can detect a truncated export.
- The first page is fetched before headers are written, so a failing query returns an error page (existing behaviour).
- Records start within 5 s of the request for a 1M-event result (SC-007).

## Event shape (export and stream share it)

The existing `eventJSON` shape is kept, with these additions when the feature is on:

```json
{
  "id": 123,
  "action": "organization:secret:add",
  "actor": { "type": "user", "id": 2, "name": "sofia" },
  "actor_credential": "access-token:7",
  "impersonator": { "type": "user", "id": 1, "name": "admin" },
  "scope": { "type": "organization", "id": 9, "name": "acme" },
  "organization_id": 9,
  "message": "Added secret for organization acme.",
  "metadata": { "name": "db", "value": "***" },
  "time": "2026-12-24T10:00:00Z",
  "ip_address": "192.0.2.10",
  "origin": "ui",
  "chain": { "prev_hash": "…", "hash": "…" }
}
```

- `id` is new and is the event's unique identifier used for deduplication (FR-015). It is always present when the feature is on.
- `organization_id` appears when non-zero.
- `chain` appears only for chained events (FR-051).
- Fields not listed here are unchanged.
- Action names in the example are illustrative; the real names come from `models/audit/action.go`.

## Errors

| Case | Response |
|---|---|
| Organization admin asks for instance scope | 403 |
| Invalid `from`/`to` | 400 with the form error (existing error page) |
| Unknown `action` | Empty result, as today |
| Query failure after headers are sent | Export stops; the total-count header lets clients detect it (existing) |
