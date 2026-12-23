# Audit Management API Contract

This is the planned REST contract for the Gitea API v1. Request/response structs and Swagger definitions belong under `modules/structs` and `routers/api/v1/swagger`. These routes use the existing API authentication and error response conventions.

## Authorization and scope

- `/admin/audit/...` requires a site administrator. The server fixes the scope to the instance; clients cannot widen or replace it with a query parameter.
- `/orgs/{org}/audit/...` requires an authorized organization owner. The server fixes the scope to that organization. Requests for another organization or instance scope are denied without returning event data.
- The feature remains unavailable while audit recording is disabled. Audit opt-in uses the existing `[audit].RECORD_OUTPUT=database` setting, which defaults to disabled.
- Every mutation records its actor and time as an audit event. Destination credentials and sensitive field values are never returned.

## Event query and export

| Method and path | Behavior |
|---|---|
| `GET /admin/audit/events` | Query instance-wide events. |
| `GET /admin/audit/events/export` | Export the same authorized query as paged NDJSON. |
| `GET /orgs/{org}/audit/events` | Query only events whose organization scope is `{org}`. |
| `GET /orgs/{org}/audit/events/export` | Export the same organization-scoped query as paged NDJSON. |

Query parameters: `from`, `to` (UTC RFC 3339 timestamps, inclusive start/exclusive end), `actor`, `action`, `target`, `page`, `limit`, and `sort` (`timestamp_asc` or `timestamp_desc`). Pagination uses the existing page/limit convention and returns `X-Total-Count`. Sorting uses timestamp plus event ID as a unique tiebreaker. Exports preserve filters and scope, return `application/x-ndjson`, and emit one event per line. The response includes the total-count header so clients can detect a truncated stream.

Event objects include stable numeric `id`, UTC `time`, actor (including explicit `type: "unknown"`), optional impersonator, action, scope, target, source IP, origin, message, and redacted metadata. The event shape is shared with the stream contract.

## Site administration

| Method and path | Behavior |
|---|---|
| `GET /admin/audit/settings` | Read retention and redaction settings. |
| `PATCH /admin/audit/settings` | Update retention age. |
| `GET /admin/audit/sensitive-fields` | List site-wide sensitive-field rules. |
| `POST /admin/audit/sensitive-fields` | Add a site-wide sensitive-field rule. |
| `PATCH /admin/audit/sensitive-fields/{field}` | Enable or disable a site-wide sensitive-field rule. |
| `GET /admin/audit/destinations` | List instance destinations and delivery/health status. |
| `POST /admin/audit/destinations` | Create an HTTPS or TLS syslog destination. |
| `GET /admin/audit/destinations/{id}` | Read destination metadata and health, never credentials. |
| `PATCH /admin/audit/destinations/{id}` | Update destination settings or enable state. |
| `DELETE /admin/audit/destinations/{id}` | Stop future routing and retain existing delivery evidence. |
| `POST /admin/audit/destinations/{id}/health-check` | Request an on-demand probe; result is available in destination status. |
| `GET /admin/audit/holds` / `POST /admin/audit/holds` | List or create an organization, user, or time-range hold. |
| `PATCH /admin/audit/holds/{id}` | Lift an active hold while retaining its record. |
| `GET /admin/audit/service-accounts` / `PUT /admin/audit/service-accounts/{username}` | List or classify an account as a service account. |
| `DELETE /admin/audit/service-accounts/{username}` | Remove the service-account classification. |
| `POST /admin/audit/integrity-checks` | Start an integrity validation. |
| `GET /admin/audit/integrity-checks/{id}` | Read the completed/running result and affected ranges. |

List endpoints are paginated. Create/update bodies use typed structs. Secret values may be submitted on create or rotation but are write-only thereafter. Invalid transport, malformed credentials, disallowed network destinations, and invalid hold ranges return the standard API error response.

## Organization destination administration

| Method and path | Behavior |
|---|---|
| `GET /orgs/{org}/audit/destinations` | Read the organization's destination and delivery health. |
| `POST /orgs/{org}/audit/destinations` | Create an organization-scoped HTTPS or TLS syslog destination. |
| `GET /orgs/{org}/audit/destinations/{id}` | Read one destination's metadata and health, never credentials. |
| `PATCH /orgs/{org}/audit/destinations/{id}` | Update destination settings or enable state, constrained to `{org}`. |
| `DELETE /orgs/{org}/audit/destinations/{id}` | Stop future routing, constrained to `{org}`. |
| `POST /orgs/{org}/audit/destinations/{id}/health-check` | Probe a destination and return its updated health status. |

Organization administrators can manage only their own destination and query only their organization's events. They cannot set site retention, holds, sensitive rules, service-account classification, or integrity checks.
