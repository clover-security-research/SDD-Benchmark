# Compliance REST contract

Use Zulip rest_path under `/api/v1/compliance`. Use ordinary Zulip session authentication with CSRF protection or API key authentication for humans. Accept `Authorization: Bearer <token>` only on explicitly enabled compliance routes. Require server enablement, acting realm and active direct membership even for owners, except owner-only delegation. Tokens cannot delegate or manage credentials. Check database authority on each request and before queued release.

Use form fields with JSON-encoded arrays and objects, query parameters for reads, UTC RFC 3339 times and integer IDs unless opaque. Return Zulip result/msg JSON with named resources, except binary downloads and JSON Lines audit exports. Lists accept after_id and limit (default 100, maximum 500), ordered by ID with next cursor. Return 400 for invalid selections, 401 for invalid credentials, 403 for denied operations, indistinguishable 404 for missing or foreign resources and 409 for incompatible states. Reject mixed selections before side effects.

| Relative route | Operation and result |
|---|---|
| /operators | Owner GET lists user IDs. POST user_id grants direct membership to a current human member. |
| /operators/{user_id} | Owner DELETE revokes membership and credentials. |
| /tokens | Human operator POST label returns token_id and secret once. GET lists own metadata. |
| /tokens/{token_id} | Issuer DELETE revokes immediately. |
| /holds | POST matter and custodian_ids returns hold_id, effective_at and membership. GET lists holds. |
| /holds/{id}/release | POST returns original release time and actor on repeats. |
| /jobs | POST selection returns queued job_id. GET lists realm jobs. |
| /jobs/{id} | GET returns selection, snapshot, progress, outcome, availability, expiry and inventory summary with exceptions. DELETE stops work and removes stored results independently of holds. |
| /jobs/{id}/attempts | GET lists attempt times, status, safe errors and next retry. |
| /jobs/{id}/retry | POST resumes a failed transfer using the same available bundle and delivery ID. |
| /jobs/{id}/links | POST for a ready bundle returns manual fetch URL and expires_at. |
| /jobs/{id}/download/{nonce} | Authenticated GET streams the complete archive. Disable caching, URL logging of nonce and redirects. Reject range requests. |
| /destinations | POST type and endpoint plus S3 fields when applicable returns destination_id. GET lists sanitized metadata. |
| /destinations/{id} | PATCH replaces configuration as a new revision. DELETE retires it. Suspend affected schedules until explicitly rebound. |
| /schedules | POST selection with required destination_id, first_run_at and interval_days (positive integer, default 7) returns schedule_id. GET lists schedules. |
| /schedules/{id} | GET shows state, next due, outstanding job and confirmed boundary. PATCH state active or suspended, optionally rebind destination for future runs after pending work ends. DELETE cancels. |
| /audit | GET accepts matter, start and end, returns paginated compliance events. |
| /audit/export | GET same filters streams all matching events through a fixed upper ID in order, including scope and actors defined in [the model](../data-model.md). Record the export separately. |

Selection requires nonempty custodian_ids, optional matter, start, end, channel_ids and destination_id. Deduplicate IDs. Reject explicit empty channels, unknown identities and start ≥ end. Matter labels never widen scope. Example decoded selection follows.

```json
{"custodian_ids":[12,18],"matter":"LIT-2027-014","channel_ids":[34],"start":"2027-01-01T00:00:00Z","end":"2027-02-01T00:00:00Z"}
```

## Transfer protocol

- Validate approved scheme, exact host, port and path at registration and each attempt. Reject userinfo, query credentials, fragments and redirects. Enforce deployment egress rules at connection time for every resolved address, including SDK retries and multipart operations. Require verified TLS with configured trust roots. Explicitly authorize private on-premises routes through the deployment proxy. Disable implicit proxy bypass, SDK region redirects and ambient credentials. Fail closed without a safe route.
- For type callback POST JSON containing delivery_id, job_id, snapshot_at, inventory_sha256, fetch_url and expires_at. A 2xx enters awaiting fetch. Require a current compliance credential at retrieval. Only a complete destination-link response counts as delivery. Record server stream exhaustion separately from disconnects, link issuance and manual downloads. Refresh expired notices with the same delivery ID and a fresh nonce. Receivers deduplicate by delivery ID.
- For type s3 require endpoint, region, bucket, access_key_id and secret_access_key. Use path-style object key `compliance/{delivery_id}.tar.gz`, verify uploaded length and checksum before confirmation, abort abandoned multipart uploads and reconcile ambiguous success before retry. No intermediary service stores the archive.
- Retry timeouts, 429 and 5xx per [attempt policy](../data-model.md). Redact credentials, fetch URLs and raw receiver errors from logs, listings and history. Stop further bytes when access ends. Customer copies already received remain outside server control.
