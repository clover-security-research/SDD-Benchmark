# Contract: REST API v1 (audit)

Request and response structs go in `modules/structs/audit.go`. Swagger is generated from route comments (`make generate-swagger`). Error responses use `#/responses/error`.

**Availability**: every endpoint returns `404` unless `[audit] COMPLIANCE = true`. The existing audit behavior has no API, so nothing changes when compliance is off.

## Authorization

| Prefix | Token scope | Caller |
|---|---|---|
| `/api/v1/admin/audit/…` | `read:admin` for GET, `write:admin` otherwise | site admin (`reqSiteAdmin`) |
| `/api/v1/orgs/{org}/audit/…` | `read:organization` for GET, `write:organization` otherwise | org owner (`reqOrgOwnership`), or a site admin |

Rules for org routes:

- Callers who aren't owners get `403`.
- An org the caller can't see gets `404`, which is the existing behavior of `orgAssignment`.
- Filter parameters only narrow the authorized scope. A `target` outside the org returns an empty list with `200`, the same as a filter that matches nothing (FR-011).

## Event listing

`GET /admin/audit/events` and `GET /orgs/{org}/audit/events`

| Query | Type | Notes |
|---|---|---|
| `since`, `before` | RFC 3339 | Time range on `timestamp_unix`, half-open `[since, before)` |
| `actor` | username | Unknown names match nothing. Matches actor or impersonator. |
| `actor_kind` | enum | See data-model `actor_kind` |
| `service_accounts` | `include` (default), `exclude`, `only` | |
| `action` | string | Exact action or family prefix (`organization:member`) |
| `target_type`, `target_id` | `system`, `user`, `organization`, `repository` + ID | Narrowing only |
| `origin` | `ui`, `api`, `cli`, `system` | |
| `sort` | `desc` (default), `asc` | By `seq` |
| `snapshot` | int64 | Chain head returned by the first page. Pass it back for stable paging (research R3). Values above the current head are clamped. |
| `page`, `limit` | int | Standard |

The response is `200` with `[]AuditEvent`. Headers:

- `X-Total-Count`
- `X-Audit-Snapshot: <seq>`
- `Link` (carries `snapshot`)

The read is recorded as `system:audit:log:view` or `organization:audit:log:view`, with the filters as metadata (FR-014). Paging requests that carry the same `snapshot` record one event per page request. That's acceptable, because pages come from deliberate reads.

## Export

`GET /admin/audit/events/export` and `GET /orgs/{org}/audit/events/export`

- Takes the same filters as listing, except `page`/`limit`. The order is `seq` ascending and the snapshot is fixed at the start.
- The response is `200 application/x-ndjson; charset=utf-8`, with a `Content-Disposition` attachment.
- The body has one `AuditEvent` JSON object per line, streamed in keyset batches of 1,000 (FR-016).
- `X-Total-Count` is the count at the snapshot, so a client can detect a truncated stream.
- The export is recorded as `…:audit:log:export`.

The existing web route `/-/admin/audit_logs/export` keeps working. In compliance mode it uses the same service function, and org settings get the same export button.

## AuditEvent (response shape)

```json
{
  "id": 123,
  "seq": 120,
  "action": "repository:visibility:update",
  "actor": {"type": "user", "id": 5, "name": "ravi", "kind": "access_token", "service_account": false},
  "actor_credential": "access-token:42",
  "impersonator": {"type": "user", "id": 1, "name": "sofia"},
  "scope": {"type": "repository", "id": 9, "name": "orga/app"},
  "owner_id": 3,
  "origin": "api",
  "message": "Changed visibility of repository orga/app to public.",
  "metadata": {"old_visibility": "private", "new_visibility": "public"},
  "ip_address": "203.0.113.7",
  "time": "2026-11-26T17:43:06Z",
  "prev_hash": "…64 hex…",
  "chain_hash": "…64 hex…"
}
```

`impersonator` and `metadata` are omitted when empty. `seq`, `prev_hash` and `chain_hash` are omitted when the event is unsealed, which only happens in exports produced with compliance off.

## Destinations

The same contract is used at the instance level (`/admin/audit/destinations`) and at the org level (`/orgs/{org}/audit/destinations`). Org level allows at most one active destination.

| Method and path | Body | Success |
|---|---|---|
| `GET …/destinations` | | `200 []AuditStreamDestination` |
| `POST …/destinations` | `CreateAuditStreamDestinationOption` | `201 AuditStreamDestination` |
| `GET …/destinations/{id}` | | `200 AuditStreamDestination` |
| `PATCH …/destinations/{id}` | `EditAuditStreamDestinationOption` (all fields optional) | `200 AuditStreamDestination` |
| `DELETE …/destinations/{id}` | | `204`. This is a soft remove; the grace period applies (FR-027). |
| `POST …/destinations/{id}/test` | | `200 AuditStreamTestResult`: `{ "ok": bool, "error": "<category>" }`. Sends one `system:audit:test` record that isn't stored in the chain. |

```json
// CreateAuditStreamDestinationOption
{ "name": "splunk", "type": "https", "url": "https://hec.example.com/services/collector/raw",
  "auth_header_name": "Authorization", "auth_value": "Splunk xxxx",           // https
  "client_cert_pem": "…", "client_key_pem": "…",                              // syslog
  "ca_cert_pem": "…",                                                         // admin only
  "enabled": true }

// AuditStreamDestination (credentials never returned)
{ "id": 1, "name": "splunk", "type": "https", "url": "https://hec.example.com/…",
  "auth_header_name": "Authorization", "has_auth": true, "has_client_cert": false,
  "enabled": true,
  "health": { "last_success": "…", "last_error": "…", "last_error_message": "connection failed",
              "failing_since": null, "backlog": 0, "lag_seconds": 0 },
  "created": "…", "updated": "…" }
```

Validation errors return `422`:

- The scheme isn't `https` or `syslog+tls`.
- The URL contains userinfo.
- The host is denied by the egress policy. Org callers get a generic message.
- `ca_cert_pem` is supplied on an org route.
- Org owners hit the org limit.

`auth_value`, `client_key_pem` and `client_cert_pem` are write-only:

- Omitting them on PATCH keeps the stored values.
- An empty string clears them.
- Audit events for these changes record `"auth": "***"` (changed) or `"auth": "unchanged"`.

## Retention (site only)

- `GET /admin/audit/retention` returns `200 AuditRetention`:

  ```json
  { "days": 365, "min_days": 90, "grace_days": 7,
    "pending_days": 200, "pending_effective": "2026-12-03T…Z", "effective_days": 365 }
  ```

- `PATCH /admin/audit/retention` with `{ "days": 200 }` returns `200 AuditRetention`. A value below `min_days` (other than `0`) returns `422`.

## Legal holds (site only)

| Method and path | Body | Success |
|---|---|---|
| `GET /admin/audit/holds?state=active\|lift_pending\|lifted` | | `200 []AuditLegalHold` |
| `POST /admin/audit/holds` | `{ "kind": "user", "target": "mallory", "reason": "Case 42" }` or `{ "kind": "time_range", "from": "…", "to": "…", "reason": "…" }` | `201 AuditLegalHold` |
| `DELETE /admin/audit/holds/{id}` | | `200 AuditLegalHold`, with `state = lift_pending` and `lift_effective` set |

## Sensitive fields (site only)

- `GET /admin/audit/sensitive-fields` returns `200 { "builtin": [...], "custom": [...] }`.
- `PUT /admin/audit/sensitive-fields` with `{ "custom": ["ssn","iban"] }` returns `200`. It replaces the custom list. Built-in names in the body are ignored.

## Verification (site only)

`POST /admin/audit/verify` with body `{ "from_seq": 0, "to_seq": 0 }` (0 means the whole chain) and an optional multipart `checkpoints` NDJSON file. It returns `200 AuditVerifyResult`:

```json
{ "ok": false, "checked": 10234, "from_seq": 1, "to_seq": 10234,
  "first_break": { "seq": 512, "type": "altered|missing|inserted|reordered|checkpoint_mismatch", "range": [512, 519] } }
```

Verification runs synchronously, bounded by the request timeout. The UI posts the same handler. For very large chains, use the CLI ([cli.md](cli.md)). The run is recorded as `system:audit:verify` with the result.

There are no `PATCH`/`DELETE` routes for events (FR-031).
