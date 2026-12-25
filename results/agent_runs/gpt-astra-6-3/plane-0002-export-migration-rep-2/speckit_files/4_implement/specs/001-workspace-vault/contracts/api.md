# Vault HTTP contract

Use Plane session authentication and CSRF protection. Paths below are relative to `/api/workspaces/{slug}/vault/`. Resolve IDs through that workspace. Disabled or unrelated resources return 404, unauthenticated access follows Plane authentication errors, insufficient privileges return 403. Use no-store for sensitive responses.

| Method and path | Access and behavior |
| --- | --- |
| POST exports/ | Active admin, empty body. Return 202 with job_id and state. Return 409 with active_job_id for overlap. |
| GET exports/ and GET exports/{id}/ | Active member, paginated history or detail. Include state, phase, processed, total, error, completed_at, expires_at, object_ref and currently valid download_url with link_expires_at. Null unavailable fields. Polling never issues a link. |
| GET exports/{id}/download/ | Active member. Return 302 Location for the same private signed GET across devices for 600 seconds from issuance. Support Range. Return 409 while unavailable and 410 when expired or insufficient lifetime remains for a new lease. |
| GET exports/{id}/audit/ | Admin, paginated sanitized access events. |
| GET, POST schedules/ and GET, PATCH, DELETE schedules/{id}/ | Admin. Accept cron, retention_days, paused and nullable destination_id. Return next_run_at and revision. DELETE stops future runs. Invalid cron, impossible dates or nonpositive/fractional days return 400. |
| GET schedules/{id}/runs/ | Admin, paginated occurrence, job, managed expiry and delivery state including skipped when unconfigured. |
| POST destinations/ and GET, PATCH, DELETE destinations/{id}/ | Admin. Kind s3, s3-compatible, gcs or https, endpoint, bucket and region as applicable, write-only credentials. Return redacted configuration and credentials_set. Require replacement on origin change. Reject deletion while scheduled. |
| POST imports/ | Existing target slug. Require current settings administration through Grants before accepting input. |
| POST /api/vault/clones/ | Absolute path. Require creation authority including DISABLE_WORKSPACE_CREATION policy and eligible Vault context. Require name and unused slug. |
| GET /api/vault/imports/{id}/ | Absolute path. Initiator with continuing mode-specific authority. Return job progress, safe error/item or target and counts for records, assets, members and invitations. |

Both import starts accept exactly one multipart file or JSON url, plus key_route (workspace or recovery) and approved recovery reference when applicable. Bind eligibility to target for migration and enabled creator workspace for clones (supply context_slug and require active membership). Check managed source access separately. Require explicit recovery authorization, approved reason and customer approval bound to archive and actor. Audit attempts including denials. Return 202 with job_id and state. Reject URL starts before network I/O at five per rolling hour for either operator or existing target. Return 429 with Retry-After seconds until both counters allow admission. Clone names share one operator counter. Return 409 for known collisions. Async failures carry code, safe item identifier and corrective message.

Audit every download request including denials and each issuance separately. Store route path and only validated nonsecret query fields such as page number. Redact headers, bodies, URL queries, redirects and provider errors from access logs and traces. Send signed `export.completed` through configured workspace webhook delivery with event_id, workspace_id, job_id, completed_at and object_ref. Retry with stable event_id. Never include links or secrets.

## Customer transfer contract

Upload the encrypted bundle by signed bucket PUT or multipart upload, or HTTPS PUT with application/octet-stream, Content-Length and Idempotency-Key equal to archive ID. Require 2xx and validate provider completion. Remote restores use GET. Require HTTPS with hostname verification, no userinfo, no implicit proxies or ambient credentials. Resolve all IPv4/IPv6 answers including mapped addresses, reject mixed or nonglobal results and metadata targets. Connect only to a validated address with original TLS name and Host, verify peer before sending and repeat for every new request, part, retry and redirect. Disable automatic redirects, cap hops, reject cross-origin authenticated redirects and never forward credentials across origins. Apply time, byte and retry bounds. Abort partial uploads when safe.
