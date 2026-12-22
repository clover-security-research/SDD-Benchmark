# Interface Contracts · Compliance Export & eDiscovery API

## HTTP API

Routes below are relative to `/api/v1/compliance`. Use Zulip JSON success and error envelopes, typed request parameters and opaque pagination cursors. The web client uses equivalent session-authenticated routes. All lookups derive the realm from the request. Invalid inputs return 400, missing authentication 401, denied permissions 403, and unavailable realm-local resources 404. Report stale or incompatible state transitions with 409 and stable feature-specific error codes.

| Method and path | Request and result | Authorization |
|---|---|---|
| GET, PATCH `/members` | List current member IDs, or apply distinct `add` and `remove` ID sets | Realm owner with rollout enabled |
| GET, POST `/holds` | List holds by optional matter/state, or submit matter key and `custodian_ids`. Return hold ID, placement and status | Operator |
| POST `/holds/{id}/release` | Record release and return released state. Repetition returns the same state | Operator |
| GET, POST `/jobs` | List jobs by matter/status or submit matter, scope, optional destination and expiry days. Creation returns sequential ID and queued state | Operator or scoped token |
| GET, DELETE `/jobs/{id}` | Read detailed status or tombstone and initiate bundle deletion | Operator or scoped token |
| POST `/jobs/{id}/download` | For a ready bundle issue a same-principal HTTPS fetch URL and expiry | Operator or scoped token |
| GET, POST `/destinations` | List redacted destination metadata or create a validated destination | Operator |
| PATCH `/destinations/{id}` | Validate replacement configuration and return redacted metadata | Operator |
| GET, POST `/schedules` | List schedules or create one with matter, custodian/channel filters, destination, positive UTC interval and initial lower bound | Operator |
| GET, PATCH `/schedules/{id}` | Read schedule with last run and cursor, or update future settings, disable, or re-enable a failed schedule | Operator |
| GET, POST `/tokens` | List token metadata or issue a `compliance_export` token and return the one-time secret | Operator |
| DELETE `/tokens/{id}` | Revoke a realm token | Operator |
| GET `/audit` | Export filtered realm compliance events as paginated JSON records ordered by timestamp and event ID. Filters include matter, event type, time range and job ID | Operator |

Operator means an active current member of the realm compliance group with rollout enabled. Owners use membership administration in their owner capacity. Token use is limited to job endpoints and authenticated fetch using `Authorization: Bearer`. Check issuer activity and permission on every call. Job IDs and cursor values carry no authority.

A scope contains nonempty `custodian_ids`, optional nonempty `channel_ids` and optional timezone-aware `start` and `end` with `start < end`. Both channel modes include direct conversations. Channel membership intervals and posts establish custodian participation at message time, intersected with the scope and snapshot cutoff. A post outside a known membership interval qualifies its own instant. Reject reversed bounds, empty identifier lists and foreign identifiers. The effective end is the earlier of the supplied exclusive upper bound and the snapshot cutoff. A valid scope with zero matches produces an importable bundle. Response fields include matter, normalized scope, creation time, captured cutoff, state, expiry, safe failure code, and delivery state/attempt count/next retry when applicable. Listing and status reads produce no compliance action event.

The fetch URL is a private application route. An authenticated grant is bound to the issuing user or token, and a webhook grant to its configured delivery identity. Default grant lifetime is five minutes capped by bundle expiry. Never expose an underlying storage URL. Record when authorized byte delivery starts after opening the verified artifact, and record successful access on complete server-side streaming. Record an interruption with its own outcome. Denied or missing artifacts do not produce a successful access event. Replays within the grant lifetime are separately attributable. Redact grants and credentials from request logs.

## Delivery

HTTPS callbacks send JSON containing the stable `delivery_id`, `event` (`compliance_export.ready`), job ID, original scope, cutoff, bundle SHA-256, fetch URL and expiry. A 2xx response acknowledges delivery. The receiver deduplicates notifications by delivery ID and uses the current grant when fetching. Use an HTTPS-only versioned callback signature with a per-destination signing secret and timestamp so receivers can authenticate notifications. Retry grants may differ. Other response classes are reported as transient or terminal, with timeouts, rate limits and 5xx retried within the configured deadline. Use configurable bounded exponential backoff with jitter, defaulting to a 24-hour retry deadline.

S3-compatible destinations accept approved HTTPS endpoint, region, bucket, optional prefix and static access credentials. Upload the native archive to an organization-scoped deterministic key with checksum metadata and encryption at rest required. Treat delivery as successful only on confirmed complete upload. Abort abandoned multipart attempts. Use deployment-approved outbound transport, current endpoint validation for DNS and network ranges, TLS verification and redirects disabled. Existing `zerver/lib/outgoing_http.py` provides outgoing HTTP policy patterns. Keep customer credentials encrypted with identifiable deployment keys and exclude them from jobs, audit extracts, logs and bundles.

## Bundle and settings

The gzip-compressed tar contains native Zulip realm, message batch, attachment record and upload files plus migration metadata and a versioned `compliance_manifest.json` with matter, normalized scope, cutoff, source identifiers, record counts and file hashes. Import the unpacked directory on a clean compatible Zulip version. Import may remap IDs. Include only the reference closure for scoped evidence. In particular, prune attachment-to-message edges and user-message metadata that refer outside scope. Include historical uploaded files referenced by included edits and import their rewritten paths. The manifest has no credentials, internal storage links, or hold inventory.

Use organization settings for owner delegation and a compliance panel for operators with holds, export jobs, schedules, destinations, token inventory and audit download. Display job and delivery states separately, including terminal failure and expiry. Keep ordinary exports in their existing panel with existing behavior. The audit extract includes actor identity and kind, timestamp, action/outcome, matter, scope, job and destination where applicable, and token/schedule/delivery attribution where applicable.
