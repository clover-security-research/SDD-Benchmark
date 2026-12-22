# Audit HTTP contract

Use the existing web authorization and CSRF machinery for Admin → Audit and Org → Audit. REST paths below are relative to `/api/v1`. Compliance routes are unavailable when the feature is disabled. Use existing Gitea admin and organization-owner role checks plus appropriate read/write token scopes. An org owner receives only the route organization's scope. Site admins may select all records, instance-only records or a single organization in the admin route. Use 401 for missing authentication, 403 for prohibited roles or scope, 400 for invalid filters, 409 for stale continuations, and 503 when required recording cannot proceed.

| Method and suffix | Allowed prefix | Contract |
| --- | --- | --- |
| GET `/events` | `/admin/audit`, `/orgs/{org}/audit` | Combine inclusive start, exclusive end, actor, action, target and scope filters. Return descending committed sequence with events and optional next cursor. |
| GET `/export` | Both | Same filters and order. Stream versioned NDJSON records and finish with a completion record. |
| GET, PUT `/destination` | Both | See current generation and sanitized health, or configure a new generation. Disable future assignment via DELETE; current pending work drains. Secrets are accepted only on writes and are never echoed. |
| GET `/destination/streams` | Both | Show active and retired generation IDs, counts and sanitized health states for the effective scope. |
| POST `/destination/streams/{id}/cancel` | Both | Cancel outstanding work with recorded actor, scope, generation, outcome and count. Serialize with claims and report any attempt already on the wire. |
| GET, PUT `/retention` | Admin | Read or change positive age in days. |
| GET, POST `/holds` | Admin | List active holds or create a conjunctive hold. |
| POST `/holds/{id}/lift` | Admin | Lift a hold without deleting its history. |
| GET, PUT `/redaction` | Admin | Read or replace the additive key list. |
| PUT `/service-accounts/{id}` | Admin | Set the account classification. |
| GET, PUT `/integrity` | Admin | Read status or change protection mode. |
| POST `/integrity/verify` | Admin | Verify against latest witness evidence. Return verified, failed or inconclusive with coverage, gaps and affected sequence ranges. |
| GET `/usage` | Admin | Daily counts and effective retention and hold coverage. |

Page cursors are opaque authenticated tokens carrying normalized filters, caller, scope, committed sequence ceiling, last sequence and purge revision. A cursor never grants permission. On purge revision change, require restart. For export use `application/x-ndjson` with event envelope `{"type":"event","event":{...}}` and final `{"type":"complete","count":N}` only after all output and terminal auditing succeeds. A missing completion record, unexpected count, invalid line or transport error means incomplete. Cancel the export on scope revocation, purge invalidation or recording failure.
