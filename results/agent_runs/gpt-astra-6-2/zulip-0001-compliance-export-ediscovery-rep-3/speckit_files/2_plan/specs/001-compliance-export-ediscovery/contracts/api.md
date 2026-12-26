# Proposed REST contract

Use Zulip API v1 form parameters (JSON-encoded lists and objects), typed views, and standard success/error envelopes. Paths below are relative to `/api/v1/compliance`. Every resource lookup includes the authenticated realm. For an authorized operator, unknown and foreign IDs return the same not-found error. Invalid scopes fail before job creation. Cursor-paginate collections with stable ID ordering and bounded limits.

| Operation | Input and response |
| --- | --- |
| Owner delegation | Extend the existing realm settings update with `can_manage_compliance_group`. Accept Nobody or an anonymous group of direct member IDs. Reject non-owner edits and audit actual additions/removals. An owner needs an explicit grant to use the routes below. |
| POST /holds, GET /holds | Create with matter and nonempty custodian_ids. Return hold ID, placement time, baseline progress and active status. List realm holds for operators only. |
| DELETE /holds/{id} | Release this hold and return released state. Repeated calls leave its release time unchanged. |
| POST /jobs | Accept custodian_ids, optional channel_ids, start, end, matter and destination_id. Return job_id, matter, queued status and snapshot boundary. Allocate standalone matter when omitted. |
| GET /jobs, GET /jobs/{id} | Return scope, snapshot time, progress, status, counts by evidence type, sanitized missing items, destination summary, attempts, delivery state and local availability. |
| POST /jobs/{id}/download-link | For a complete available bundle, return a url field containing a bundle-specific URL expiring at the earlier of 15 minutes or bundle expiry. Record issuance. |
| GET /fetch/{grant} | Bearer capability usable by the intended receiver without a Zulip session. Resolve its realm, bundle and responsible operator server-side. Recheck live authority and availability, stream the whole archive over TLS, disable caches, redact the URL from access logs. Audit start and terminal outcome. |
| DELETE /jobs/{id} | Cancel delivery and revoke availability, then clean up storage. Omit deleted jobs from listings. Repeated deletion has no side effects. |
| POST /destinations, PATCH /destinations/{id}, GET /destinations | Accept type webhook with HTTPS URL, or type s3 with HTTPS endpoint, region, bucket and credentials. Return sanitized metadata and version. Credentials are write-only. |
| POST /schedules, PATCH /schedules/{id}, GET /schedules, DELETE /schedules/{id} | Accept matter, job scope, destination_id, UTC start time and recurrence (daily or weekly). Return next due time, last delivered boundary and outstanding run. Changes apply prospectively. A scope change starts a new baseline. Cancellation stops future delivery. |
| POST /tokens, GET /tokens, DELETE /tokens/{id} | Interactive operator issues or revokes their own automation credential. Return secret only on creation. Automation cannot delegate or mint credentials. |
| GET /audit | Filter by matter and stable cursor. Return paginated JSON events through a fixed high-water mark so a reviewer can export the full history while new events arrive. |

Existing session/API-key authentication on discovery routes checks live authority. A dedicated Bearer credential is accepted only on explicitly scoped discovery routes. Keep token-authenticated polling out of session and routine activity listings. Empty custodian or explicit empty channel arrays, a start at or beyond end, invalid destinations, and cross-realm references produce documented request errors. Dates are UTC, start inclusive and end exclusive. Omitted channels permit DMs. An explicit channel filter excludes DMs. Return success with zero message count for a valid empty result.
