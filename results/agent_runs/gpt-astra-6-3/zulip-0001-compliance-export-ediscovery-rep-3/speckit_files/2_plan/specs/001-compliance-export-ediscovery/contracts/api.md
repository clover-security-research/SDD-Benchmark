# Compliance API contract

Proposed realm-hosted `/api/v1/compliance` routes use Zulip REST dispatch, typed form parameters (JSON for lists and objects), standard success and error envelopes and HTTP 200 for accepted asynchronous requests. Use RFC 3339 UTC times, numeric source IDs and opaque resource IDs. Lists accept cursor and limit (default 50, maximum 100) and return items and next_cursor. Validate the complete request before mutation.

Require server enablement and active same-realm effective membership for human operators using normal Zulip authentication. Only owners manage delegation, without requiring operator membership. A dedicated Bearer token is accepted only for jobs, schedules, destinations and operator download operations. Revalidate issuer, epoch and token on each use. Recipient routes instead require a provisioned destination client identity plus the bound grant. Reject invalid authentication with 401, missing permission with 403, unknown and foreign objects identically with 404, invalid input with 400 and incompatible state with 409. Return stable error codes and sanitized messages.

| Method and path | Input and outcome |
|---|---|
| GET, PUT /delegation | Owner reads or atomically replaces user_ids and subgroup_ids with expected revision. Return new revision and effective IDs. Empty sets revoke all. |
| POST, GET /holds | Human supplies name, matter_ref and custodian_ids. Create matter if absent. Return hold_id, original membership, actors, activation, release and preservation progress. GET lists holds. |
| POST /holds/{id}/release | Human releases once. Replays return original release details. |
| POST, GET /tokens | Human supplies label. Return token_id and one-time secret. Inventory shows issuer, label, dates and status only. |
| DELETE /tokens/{id} | Human revokes credential and dependent access. |
| POST, GET /destinations | Register approved HTTPS callback URL and recipient identity or S3 endpoint, bucket, region, access key and secret. Return sanitized ID, kind, alias and revision. |
| PATCH, DELETE /destinations/{id} | Replace configuration or disable. Suspend affected schedules until rebound. |
| POST, GET /jobs | Submit scope, optional existing matter_ref and destination_id. Generate matter if omitted. Return job_id, effective scope, matter, cutoff and status. GET lists realm jobs. |
| GET, DELETE /jobs/{id} | Detail includes progress, inventory, gaps, error codes and independent delivery status. Delete cancels work and removes bundle access. |
| POST /jobs/{id}/links | Ready and available only. Return recipient-bound URL and expires_at. |
| GET /downloads/{nonce} | Stream authenticated archive with digest and no-store headers. Invalidated, expired or wrong-recipient grants return 404. |
| POST, GET /schedules | Supply job scope, optional matter_ref, destination_id, frequency=weekly and first_run_at. Return schedule_id, next run and confirmed checkpoint. GET lists schedules. |
| GET, DELETE /schedules/{id} | Inspect scope, last outcome and pending run or stop future work and pending delivery. |
| GET /matters/{ref}/audit | Human downloads ordered UTF-8 JSON Lines with schema version and event fields from the data model. Include linked delegation, token and destination history and this export request through a stated boundary. Record completion separately. |

Scope requires custodian_ids and accepts channel_ids, start and end as defined in [the model](../data-model.md). Only routine automated status polling skips event creation. Redact sensitive form fields, authorization, URL paths containing grants and destination details from logs, traces and errors.

## External delivery

POST JSON to approved callback with delivery_id, job_id, matter_ref, cutoff, sha256, size, fetch_url and expires_at. Use delivery_id as Idempotency-Key. A 2xx response means accepted. Issue fresh 15-minute grants on retries and invalidate replaced grants. After a complete authenticated stream, recipient POSTs delivery_id and sha256 to `/deliveries/{id}/receipt` using the same provisioned client identity. Match recorded stream completion and digest before confirmation. Duplicate matching receipts are idempotent. Operator downloads do not confirm customer delivery.

Upload directly to the approved bucket under `compliance/{delivery_id}.tar.gz`. Verify size and checksum via provider checksum or streamed readback before confirmation. Reconcile an existing matching object after a lost response. Abort abandoned multipart uploads. Retry timeouts, 429, 5xx and missing receipts after 1, 5, 30 and 120 minutes by default, configurable and bounded by expiry. Permanent errors fail immediately. Never follow redirects. Validate scheme, host, port and resolved address at connection time, enforce network egress restrictions and TLS verification for both transports.
