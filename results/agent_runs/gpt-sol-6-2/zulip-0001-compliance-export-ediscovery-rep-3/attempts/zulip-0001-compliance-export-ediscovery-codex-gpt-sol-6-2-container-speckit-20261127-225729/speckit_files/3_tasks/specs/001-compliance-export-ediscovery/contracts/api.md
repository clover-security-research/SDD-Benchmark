# Compliance REST and delivery contract

Proposed routes use the normal Zulip JSON success/error envelope and OpenAPI conventions. All paths below are relative to `/api/v1/compliance`. Realm comes from the authenticated organization and host. An active operator uses normal Zulip authentication. An explicit compliance Bearer credential is accepted only on export CRUD and operator fetch routes, with attribution to its live issuer. Owner delegation uses the existing realm settings surface with an owner-only update guard and direct membership. Disabled or unauthorized operations are denied. Out-of-realm resource lookups return the same response as nonexistent resources. Validation rejects references outside the realm without disclosing their existence.

| Method and path | Request and result |
| --- | --- |
| POST /holds | Nonblank matter and nonempty custodian ID list. Return hold ID and placement time after preservation becomes effective |
| POST /holds/{id}/release | Idempotently release and return the release time |
| GET /holds | Paginated hold inventory for authenticated operators |
| POST /exports | Nonempty custodian IDs, optional UTC inclusive start and exclusive end, channel IDs, matter and destination ID. Return sequential job ID and queued status immediately |
| GET /exports | Cursor-paginated jobs in descending ID order, including collection and delivery status |
| GET /exports/{id} | Normalized effective filters, cutoff when established, statuses, counts and safe failure reason, expiry, and optional schedule ID. An empty ready result has explicit zero counts |
| POST /exports/{id}/download | Mint a ready bundle grant with an expiry no later than the bundle expiry. The default grant lifetime is five minutes |
| GET /exports/{id}/bundle | Validate the grant and current operator or receiver authorization on each fetch. Stream the artifact with private, no-store caching semantics. Record successful transfer, attributing receiver fetches to the job actor and receiver |
| DELETE /exports/{id} | Idempotently revoke access and cancel work. Return success once deletion is recorded and durable hosted storage cleanup has been secured |
| POST, GET /destinations | Configure or list the realm's authorized destination versions. Credential fields are write-only |
| PATCH /destinations/{id} | Rotate the version or disable delivery |
| POST, GET /schedules | Configure or list incremental schedules. Create with matter, filters, approved destination and UTC recurrence interval |
| PATCH /schedules/{id} | Update or disable future runs. Changes to filters/destination take effect as a new baseline after current work settles |
| POST, GET /credentials | Issue a compliance-only secret once or list credential metadata through this dedicated route |
| DELETE /credentials/{id} | Revoke idempotently |
| GET /audit | Stream a stable, cursor-bounded JSON Lines audit export, optionally filtered by matter and UTC time range |

Date ranges require start before end. Duplicate IDs normalize to unique sorted IDs. Missing channel filters include all eligible conversations. Supplied filters restrict channels while preserving responsive DMs. Use standard validation, permission and not-found responses with stable machine-readable error codes, including unavailable bundle, expired grant, and incomplete collection. Responses and operational logs redact destination credentials and grants. Do not log protected fetch query values.

## Customer delivery

- An authorized HTTPS webhook receives a JSON completion notice with event version, stable delivery ID, job ID, matter, cutoff, checksum, grant expiry and fetch URL. A 2xx acknowledges delivery. Retries keep the delivery ID and may mint a fresh grant. The receiver presents its configured authentication on fetch. The destination version and job generation must still be authorized at redemption.
- S3-compatible delivery uploads the same bundle under a deterministic object key derived from the realm and job. Configure endpoint, region, bucket, optional prefix and write-only credentials. Verify TLS and enforce deployment-approved egress at connection time for both destination types. Support approved private routes explicitly. Transient errors retry with backoff until the deadline. Definitive failures surface to the operator. An admitted external request can complete during concurrent revocation.
- Audit exports include hold placement/release, job creation/deletion, delivery outcomes, successful downloads and credential lifecycle. Each record includes immutable actor/provenance, UTC timestamp, applicable matter, scope, destination descriptor and outcome. Polls and grant values are excluded. Job deletion leaves its audit history accessible.
