# Compliance API and web interface

Proposed routes use Zulip response envelopes and typed endpoint validation. API paths below are relative to `/api/v1`. Provide corresponding CSRF-protected browser routes where applicable. Return UTC RFC 3339 timestamps and numeric job IDs. Lists use bounded cursor pagination with stable ID ordering.

| Method and path | Request and successful result |
| --- | --- |
| GET/PATCH `/compliance/operators` | Owner-only group inventory and atomic membership updates using user ID lists. Owners outside the group can manage delegation. |
| GET/POST `/compliance/holds` | List holds or create with `matter` and `custodian_ids`. Return the hold ID, custodian references and lifecycle timestamps. |
| POST `/compliance/holds/{id}/release` | Release the hold and return its resulting state. |
| GET/POST `/compliance/jobs` | List or create using `custodian_ids`, optional `start`, `end`, `channel_ids`, `matter` and `destination_id`. Return the accepted job and effective scope. |
| GET/DELETE `/compliance/jobs/{id}` | Inspect or logically delete. Inspection includes capture timestamp, generation status, hosted availability and expiry, delivery status and sanitized failure reason. |
| POST `/compliance/jobs/{id}/download-link` | Current interactive operator obtains a short-lived link and expiration for an available bundle. |
| GET `/compliance/download/{grant}` | Stream archive after verifying grant, current operator session or designated recipient proof, and live bundle availability. Return private no-store responses. Audit an authorized transfer before serving bytes. |
| GET `/compliance/destinations` | List realm-approved revisions with safe labels and delivery type. Destination provisioning/approval uses deployment-managed configuration for the pilot, including encrypted operator-supplied delivery credentials. |
| GET/POST `/compliance/schedules` | List or create with job scope, approved destination and initial UTC interval anchor. First interval is due after seven days. Subsequent intervals derive from the recorded boundary. |
| PATCH `/compliance/schedules/{id}` | Pause or resume the schedule. Resume retains the outstanding interval and permits retry or regeneration for that interval. |
| GET/POST `/compliance/credentials` | Interactive operator lists their credentials or creates one with a label. Creation returns credential ID and one-time secret. |
| DELETE `/compliance/credentials/{id}` | Interactive issuer revokes a credential. |
| GET `/compliance/audit` | Export the realm ledger as paginated JSON records, with optional timestamp or matter filters. Include stable cursor and an upper-bound ID for consistent traversal. |

Use a route-scoped Bearer credential on job create/list/inspect/delete. Restrict credential administration, hold management, audit export and interactive grants to browser operators. Resolve the user and realm from trusted auth context. For disabled realms and foreign objects, return a non-disclosing response. Reject malformed scopes with a typed validation error, and unavailable same-realm bundles with a consistent error shared by all unavailable states.

Use a dedicated settings panel for holders of the compliance role and an owner-only delegation control. Show generation and delivery independently. Never publish hold details through realm bootstraps, generic activity feeds or custodian notifications.

## Delivery contract

- HTTPS receives a POST with schema version, delivery ID, job ID, capture time, bundle digest, fetch URL and expiration. A recipient authenticates to the fetch endpoint using independently provisioned recipient credentials. HTTPS 2xx acknowledges delivery of the notice. The fetch is separately audited. Recipients deduplicate by delivery ID. Retries can supply a fresh grant for the same delivery ID.
- S3 receives the encrypted-in-transit archive at an immutable realm-approved key derived from the delivery ID. Verify that a previously committed object at that key matches expected size and digest before recording success. Provider credentials stay server-side.
- Retry transient network failures, throttling and server errors within the retry window. Approval, TLS, credential and permanent destination errors are visible failures. Queue processing and status polling never expose delivery secrets.
