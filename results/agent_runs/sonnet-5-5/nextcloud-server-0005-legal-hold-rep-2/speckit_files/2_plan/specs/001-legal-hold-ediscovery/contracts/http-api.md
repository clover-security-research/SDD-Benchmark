# HTTP API Contract

Base: `/apps/legal_hold` (page routes) and `/ocs/v2.php/apps/legal_hold/api/v1` (OCS, JSON, CSRF-protected, authenticated users only). Every endpoint returns `403` for users without access and `404` for missing cases only after the access check (no existence leak). Mutations on a closed case return `409`. Credentials are never present in any response.

Roles: **Manager** (admin or delegated group), **Owner**, **Member** (owner or member), **Admin**, **Custodian** (self).

| Method | Path | Who | Purpose (FR) |
|--------|------|-----|--------------|
| GET | `/cases` | any authenticated | own/member cases; admin: all (FR-005) |
| POST | `/cases` | Manager | create case (FR-001/002) |
| GET | `/cases/{id}` | Member, Admin (read case + log only) | case detail |
| POST | `/cases/{id}/close` | Owner, Admin | close (FR-038) |
| DELETE | `/cases/{id}` | Owner, Admin; closed only | delete (FR-039) |
| POST | `/cases/{id}/handover` | Owner, Admin | `{uid}` must be a Manager |
| GET/POST/DELETE | `/cases/{id}/members[/{uid}]` | Owner, Admin (write); Member (read) | FR-003; admin self-add logged |
| GET | `/accounts/search?q=` | Member | custodian picker; q ≥ 3 chars, ≤ 25 results (FR-007) |
| GET/POST/PATCH/DELETE | `/cases/{id}/custodians[/{uid}]` | Member | add (with notice text), change hold type, remove |
| POST | `/notices/{custodianId}/acknowledge` | the custodian only | FR-022; refuses anyone else |
| POST/GET/DELETE | `/cases/{id}/searches[/{sid}]` | Member | create (scope, sources, filter), list, delete result set |
| POST | `/cases/{id}/searches/{sid}/rerun` | Member | `{mode: supersede|keep}` |
| GET | `/cases/{id}/searches/{sid}/results` | Member | paginated, grouped by custodian, incomplete flags |
| GET | `/search/properties` | Member | provider properties for the filter builder |
| GET | `/cases/{id}/items/{itemRef}` | Member + current custodian | viewer data; page route `/apps/legal_hold/cases/{caseId}/items/{itemRef}` serves the SPA |
| GET | `/cases/{id}/items/{itemRef}/download` | same | original or preserved copy; logged |
| GET | `/cases/{id}/items/{itemRef}/preview` | same | preview image |
| PUT/DELETE | `/cases/{id}/items/{itemRef}/tags/{tagId}` | same | review tag; logged |
| GET/POST | `/cases/{id}/tags` | Member | list/create custom tags |
| POST | `/cases/{id}/exports` | Member | body: `resultSetId`+`tagIds?` or `refs[]` (≤ 50,000, else `400` whole request) |
| GET | `/cases/{id}/exports[/{eid}]` | Member | status, progress, unresolved refs, deliveries |
| POST | `/cases/{id}/exports/{eid}/retry` | Member | retry failed export |
| GET | `/cases/{id}/exports/{eid}/download` | Member | ZIP while unexpired; logged |
| GET/POST/PATCH/DELETE | `/cases/{id}/destinations[/{did}]` | Member | credentials write-only; PATCH of endpoint clears on-premises |
| POST | `/cases/{id}/destinations/{did}/test` | Member | returns `{status, message(≤4KB)}` or refusal reason |
| POST | `/cases/{id}/exports/{eid}/deliveries` | Member | `{destinationId}` |
| PUT | `/admin/destinations/{did}/on-premises` | Admin only | approve/revoke (FR-035) |
| GET | `/cases/{id}/log` | Member, Admin | read-only log (FR-040/042) |
| GET/PUT | `/admin/settings` | Admin | defaults, notice template, reminder intervals, retention |
| GET | `/admin/preserved-usage` | Admin | per-account preserved bytes (FR-043) |

Error body: `{ "ocs": { "meta": { ... }, "data": { "message": "<human text>", "code": "<stable code>" } } }`. Stable codes include `invalid_item_reference`, `not_custodian`, `case_closed`, `silent_member_conflict`, `export_too_large`, `destination_blocked`.

Rules shared by all item endpoints: `ItemAccessService` runs first; refused attempts write a case-log entry; custodians (who are not members) receive `403` and no log or case details.
