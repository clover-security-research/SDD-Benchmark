# Contract: Audit HTTP API

**Feature**: `001-audit-log-streaming` | **Date**: 2026-12-24

Every capability is available through the API with the same permissions as the web UI (FR-039). Routes are only registered when `[audit] COMPLIANCE_ENABLED = true` (FR-038). Routes follow `docs/guidelines-backend.md`: JSON bodies and responses are structs in `modules/structs/`, lists are paginated with `page` and `limit`, and edit parameters are optional where the guidelines require.

## Access rules

| Caller | Allowed | Denied |
|---|---|---|
| Site admin | All site routes; org routes for any org | Nothing |
| Org admin | Org routes for orgs they administer | Site routes; instance scope and other orgs get 403 with a clear message; a non-admin gets 404 |
| Other users | Nothing | 404 for every audit route, so the response does not reveal whether events exist (FR-015) |

## Site routes (site admin)

| Method | Path | Purpose | FR |
|---|---|---|---|
| GET | `/api/v1/admin/audit/events` | Query events. Filters: `start`, `end`, `actor`, `action`, `scope_type`, `scope_id`, `origin`, `organization`. Paginated | FR-011, FR-013, FR-014 |
| GET | `/api/v1/admin/audit/events/export` | NDJSON stream of the query, oldest first, no full result held in memory | FR-014 |
| GET / PATCH | `/api/v1/admin/audit/settings` | Retention days, hash chain on or off | FR-027, FR-032 |
| GET / PUT / DELETE | `/api/v1/admin/audit/destination` | Site stream destination. Credentials are write-only: the response never includes them | FR-017, FR-024, FR-026 |
| POST | `/api/v1/admin/audit/destination/test` | Run the health probe now | FR-026, SC-008 |
| GET / POST | `/api/v1/admin/audit/holds` | List holds, place a hold (`scope_type`, target, `from`, `to`, `description`) | FR-029 |
| POST | `/api/v1/admin/audit/holds/{id}/lift` | Lift a hold. Not reversible | FR-030 |
| GET / POST / DELETE | `/api/v1/admin/audit/sensitive-fields` | Admin-added names. Built-in names cannot be deleted (returns 409) | FR-010 |
| GET | `/api/v1/admin/audit/purges` | Purge records | FR-031 |
| POST | `/api/v1/admin/audit/verify` | Run chain verification; returns `intact`, `checked`, and `first_inconsistency` when not intact | FR-033, FR-034 |
| PUT / DELETE | `/api/v1/admin/audit/service-accounts/{user}` | Flag or unflag a service account | FR-036 |

## Organization routes (org admin of the org)

| Method | Path | Purpose | FR |
|---|---|---|---|
| GET | `/api/v1/orgs/{org}/audit/events` | Query, scoped to the org. Filters: time, actor, action, target. Scope filters cannot widen the org | FR-012, FR-013 |
| GET | `/api/v1/orgs/{org}/audit/events/export` | NDJSON export, scoped | FR-012, FR-014 |
| GET / PUT / DELETE | `/api/v1/orgs/{org}/audit/destination` | Org stream destination | FR-018 |
| POST | `/api/v1/orgs/{org}/audit/destination/test` | Run the probe now | FR-026 |

## Web routes

Existing routes stay: `/admin/audit`, `/admin/audit/export`, `/org/{org}/settings/audit_logs`. New routes sit beside them under `/admin/audit/…` and `/org/{org}/settings/audit/…`. Each form posts to the same service function as the API route.

## Errors

| Status | When |
|---|---|
| 400 | Invalid filter or hold scope, `from` not before `to`, unknown action |
| 403 | Org admin asks for instance scope or another org |
| 404 | Feature off, or caller is not an admin of the scope (FR-015) |
| 409 | Built-in sensitive-field removal, lifting an already lifted hold |
| 422 | Destination address rejected by the egress policy, or plaintext transport |

Error bodies never include credential values or event content.
