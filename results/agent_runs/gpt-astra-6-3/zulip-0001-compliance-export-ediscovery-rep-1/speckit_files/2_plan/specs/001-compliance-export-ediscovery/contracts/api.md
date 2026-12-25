# Compliance REST contract

Proposed prefix `/api/v1/compliance` on the authenticated realm host. Follow Zulip form parameters with JSON-encoded arrays and objects, GET query parameters and JSON success envelopes with result, msg and the fields below. Use ordinary Zulip authentication including session CSRF protections, or `Authorization: Bearer <token>` only on operator routes except token management. Require enabled deployment, active realm and current grant for every operator request. Owners can manage delegation without discovery. No session creation for bearer requests. Skip ordinary activity for bearer traffic and status polls.

| Method and suffix | Input | Success payload |
| --- | --- | --- |
| GET operators | Owner only | group_id, effective user_ids |
| POST operators | Owner only, add/remove arrays of direct user IDs or subgroup IDs in separate user_ids and subgroup_ids objects | effective user_ids after atomic update |
| POST holds | matter, custodian_ids | hold_id, activated_at |
| GET holds | Optional matter | holds with actors, scope and release metadata |
| POST holds/{id}/release | None | Original released_at and released_by, including repeats |
| POST jobs | Scope, optional destination | job_id, state, cutoff, resolved scope |
| GET jobs | Optional before_id, limit | jobs newest first across realm, next cursor |
| GET jobs/{id} | None | Job summary, inventory counts, exclusions, gaps, retry and expiry times |
| POST jobs/{id}/links | Verified available bundle | url, expires_at |
| GET jobs/{id}/download/{nonce} | Matching authenticated issuer and unexpired link | Stream archive as attachment, no-store |
| POST jobs/{id}/receipts | Callback transfer_id and sha256 after complete fetch | confirmed_at, idempotent |
| DELETE jobs/{id} | None | Empty success |
| POST schedules | Scope, destination, first_run_at and interval_days (positive integer, default 7) | schedule_id, next_run_at |
| GET schedules | None | Scopes, safe destination aliases, last confirmed and next run times, stopped status |
| POST schedules/{id}/stop | None | stopped_at, idempotent |
| POST tokens | Ordinary operator authentication, label | token_id and secret once |
| GET tokens | Ordinary operator authentication | Own token IDs, labels, creation and revocation times |
| DELETE tokens/{id} | Ordinary issuer authentication | revoked_at |
| GET history | Optional start, end, matter | UTF-8 NDJSON stream of [events](../data-model.md) in ID order |

Use HTTP 200 for accepted work and successful reads. Summaries include job_id, matter, cutoff, scope, state, safe destination alias and failure code. Never return credentials or callback query strings. Redact nonce paths throughout proxy and application logs. Bind callback links and receipts to the initiating principal including token ID. Other current operators can issue their own links for available realm jobs. Manual downloads do not confirm callbacks.

Scope requires nonempty integer custodian_ids. Optional matter, start, end and nonempty channel_ids. Deduplicate IDs, reject foreign or unknown members uniformly, accept protected former identities by local evidence ID mapping. Use RFC 3339 UTC timestamps, start inclusive, end exclusive, start before end. Cap end at snapshot cutoff. Omitted start is unbounded. A future-only valid window yields zero. Match channel authors and all direct participants. Explicit channels exclude DMs. Apply original send time and channel at snapshot, reporting removals from previous scheduled scope as ID-only tombstones.

Destination is one tagged object. Type callback requires url. Type s3 requires endpoint, region, bucket, access_key_id and secret_access_key with optional prefix. See [transport](bundle.md).

Return Zulip error envelopes with result=error, msg and stable code. Use 400 INVALID_SCOPE or INVALID_DESTINATION without identifying invalid members, 401 for invalid authentication, 403 for unavailable authority, identical 404 NOT_FOUND for absent and foreign objects or invalid links, 409 INVALID_STATE and 429 for throttling. Job failures distinguish MISSING_FILE, INVENTORY_MISMATCH, DESTINATION_BLOCKED, AUTHORITY_LOST and RETRIES_EXHAUSTED with safe local references. Audit substantive changes and failures, link issuance, stream start, completion and interruption separately.
