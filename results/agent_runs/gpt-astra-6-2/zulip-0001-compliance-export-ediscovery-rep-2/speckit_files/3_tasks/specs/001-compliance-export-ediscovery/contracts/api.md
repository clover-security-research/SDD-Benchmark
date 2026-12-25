# Compliance API and delivery contracts

Proposed paths below are relative to `/api/v1/compliance`. Use Zulip form parameters, JSON-encoded arrays/objects, and the standard JSON success/error envelope. Integer IDs are local references, timestamps are UTC Unix seconds. Collection reads return bounded keyset pages with an opaque next cursor. A successful create returns immediately after the transaction commits.

| Method and resource | Request | Success payload or effect |
|---|---|---|
| PUT /authority | custodian-style array of active human user IDs in member_ids | Replace effective operator set atomically, recording each grant/removal. Owner authentication only; allow empty. |
| GET /authority | Owner authentication | member_ids |
| POST /holds | matter, custodian_ids | hold_id, activation time |
| GET /holds | Optional matter | Holds, scope and release state |
| POST /holds/{id}/release | None | Release time; repeat returns same result |
| POST /jobs | custodian_ids, optional matter, start, end, channel_ids, destination_id | job_id, effective matter, pending |
| GET /jobs and GET /jobs/{id} | Optional cursor for list | Scope, snapshot time, status, counts, availability limits, expiry, redacted delivery attempts/failures as applicable |
| POST /jobs/{id}/links | None | Short-lived url and expires_at, only for a complete available bundle |
| GET /downloads/{grant} | Redeem issued capability over TLS | Stream logical tar.gz through the gated service. Never redirect to storage. |
| POST /jobs/{id}/retry | None | Existing job and interval, updated attempt state |
| DELETE /jobs/{id} | None | Immediately revoke links and tombstone job |
| POST /destinations, PATCH or DELETE /destinations/{id}, GET /destinations | Type-specific configuration; updates create a revision | ID, revision, redacted origin and bucket/prefix as applicable |
| POST /schedules, PATCH or DELETE /schedules/{id}, GET /schedules | Job scope, destination_id, weekly cadence and UTC anchor; patch supports pause/resume | ID, next run, confirmed cutoff and outstanding job. Scope/destination changes apply to future intervals; changing evidence scope starts a new baseline. |
| POST /tokens, GET /tokens, DELETE /tokens/{id} | Operator's ordinary authenticated credential; optional label at issuance | Issue own token once, list own metadata, revoke own token |
| GET /audit | Optional matter and UTC bounds, cursor | Exportable JSON events ordered by time and ID; freeze upper bound per export, log the export once, then page to that bound |

Apply server and Cloud rollout gates first. Authority endpoints are an owner-only bootstrap exception. Other endpoints require current active direct membership; ownership or an admin role alone is insufficient. Sessions require normal CSRF handling. Ordinary API authentication can act for the signed-in operator. Also accept a dedicated bearer token only on operational compliance endpoints; bearer credentials cannot mint credentials or grant authority. Scheduled runs and callback grants revalidate the originating authority, realm, token (if any) and destination. Routine polls do not create sessions, activity or audit rows. Mark audit reads and all substantive operations with the durable identities in the model.

Validate complete input before writing. Reject empty custodian/channel sets, invalid time bounds, foreign or unknown references and unapproved destinations. Use indistinguishable missing/foreign resource errors, including link redemption. Inactive or unauthorized credentials receive authentication/permission errors. Invalid state returns a documented conflict and invalid input a field error. Omitted channels include qualifying DMs; explicit channels exclude all DMs. An empty match is a successful zero-count job.

## Transport and confirmation

Callbacks POST JSON containing job_id, matter, delivery_id, fetch_url and expires_at. Retry with the same delivery_id and a fresh short-lived grant. HTTPS 2xx acknowledges notice only. Capability redemption permits the intended external reviewer without an ordinary Zulip session; bind it to the issuing realm/authority and check current access and bundle state on every request. Redact grant paths in application, proxy and access logs. Record stream start, interruption and completed server-side transmission separately. Only the full successful transmission confirms callback delivery. A server cannot attest that a client retained bytes after transmission.

For S3 use a deployment-approved HTTPS endpoint, TLS trust roots, explicit region and customer-scoped credentials, path-style addressing where required and a stable prefix/job key. Stream/multipart upload, verify size and checksum against the sealed inventory before confirming; on lost acknowledgement verify the same key before retry. Do not use a multipart ETag as a content checksum. Enforce exact origin, approved IP ranges and bucket/prefix at connection time, including DNS changes; disable redirects, endpoint discovery and ambient credential fallback. Route both transports through deployment-controlled egress. Private endpoints require explicit realm-specific approval. Bound timeouts and retry transient errors with exponential backoff, jitter and a configured attempt limit. Expose sanitized terminal failure; never log request secrets, callback grants or signed headers.
