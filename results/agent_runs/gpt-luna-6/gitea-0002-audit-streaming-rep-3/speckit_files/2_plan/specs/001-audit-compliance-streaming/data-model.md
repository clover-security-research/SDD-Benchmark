# Data Model: Audit Log and Compliance Streaming

The current `audit_event` table and `models/audit.Event` remain the canonical event store. Names below describe logical records; exact field names should follow existing Gitea model conventions.

## Audit event (existing, extended)

One immutable record of a covered action.

| Field | Description |
| --- | --- |
| `id` | Existing database sequence used for stable ordering. |
| `event_id` | New stable UUID exposed to clients and destinations for deduplication. Unique and immutable. |
| `action` | Existing typed action identifier, expanded for covered actions. |
| `actor_type`, `actor_id`, `actor_name` | User, token, runner, or unresolved actor attribution captured at record time. |
| `actor_credential` | Credential reference/type where known; never a credential secret. |
| `impersonator_id`, `impersonator_name` | Existing optional administrator attribution. |
| `scope_type`, `scope_id`, `scope_name` | Existing affected scope: instance, organization, repository, or user. |
| `organization_id` | Organization authorization boundary for organization-owned resources; zero for instance-only or non-organization events. |
| `target_type`, `target_id`, `target_name` | Structured target of the action, separate from the event's scope. |
| `outcome` | Successful, denied, or failed; error details are summarized without secrets. |
| `occurred_at` | Event timestamp in UTC. |
| `source_ip` | Client IP where available, otherwise an explicit unavailable marker. |
| `origin` | Existing UI/API/CLI/system origin. |
| `context` | Structured action-relevant parameters and changed fields, including before/after values where available. Sensitive keys are recursively redacted before serialization and persistence. |
| `message` | Existing concise human-readable rendering from action and safe context. |

**Validation**: `event_id` is unique; action and actor type are known values; event order uses timestamp plus database ID; context contains only action-relevant data; configured sensitive-field names match case-insensitively at every nesting level and their values are replaced with `***` before persistence.

## Audit settings (new singleton)

Stores mutable site-level policy managed by site administrators.

| Field | Description |
| --- | --- |
| `retention_days` | Number of days before an unheld, fully delivered event body is eligible for removal; defaults to 365. Zero retains event bodies indefinitely. |
| `sensitive_fields` | Case-insensitive field-name list; seeded with `password`, `token`, `access_token`, `refresh_token`, `secret`, `client_secret`, `api_key`, `private_key`, `credential`, and `credentials`. |
| `updated_by`, `updated_at` | Last administrator and update time. Each change also emits an audit event. |

The existing `[audit].RECORD_OUTPUT` setting remains the default-off master gate. It is not duplicated as mutable database state.

## Service-account designation (new user state)

An auditable `is_service_account` boolean on the existing user record indicating that routine application actions by the account are omitted. The setting action itself, and actions affecting audit controls, security, identity, or service-account designation, remain recorded.

**Validation and transitions**: Only site administrators can mark or unmark an account. Each transition records actor, target user, previous state, new state, and time.

## Audit destination (new)

One configured site-wide or organization-scoped stream endpoint.

| Field | Description |
| --- | --- |
| `id` | Database identifier. |
| `scope_type`, `scope_id` | Instance or organization; organization administrators can manage only their organization. |
| `name` | Administrator-supplied display label. |
| `protocol`, `format` | HTTPS with NDJSON, or TLS syslog with RFC 5424. |
| `endpoint` | Validated destination address. |
| `authentication` | Write-only/secret material encrypted with `modules/secret` and `setting.SecretKey`; never returned in API responses or logs. |
| `enabled` | Whether new applicable events are queued. |
| `health_status`, `last_success_at`, `last_failure_at`, `last_error` | Sanitized destination status visible only to its administrator. |
| `created_by`, `updated_by`, timestamps | Administrative provenance. Changes are audited. |
| `deleted_at` | Nullable soft-removal time; retain the destination record while it has pending deliveries. |

**Validation**: Require HTTPS for HTTP destinations and TLS for syslog. Reject unsupported schemes and destinations forbidden by instance egress policy. Re-check with dial-time policy on every delivery, including redirects. Organization destinations receive only events whose `organization_id` matches; site destinations receive all applicable events.

## Audit delivery (new durable outbox)

One destination-specific delivery record for an event.

| Field | Description |
| --- | --- |
| `event_id`, `destination_id` | Event/destination pair; unique to prevent duplicate queue records. |
| `status` | Pending, delivered, retrying, or terminal failure requiring administrator action. |
| `attempt_count`, `next_attempt_at` | Retry scheduling with bounded exponential backoff. |
| `delivered_at` | Time of successful response. |
| `last_status_code`, `last_error` | Sanitized outcome; no credential or event secret values. |

**State transitions**: `pending → delivered` on accepted delivery; `pending → retrying → delivered` for transient failure; `retrying → terminal failure` when policy or destination configuration requires administrator action. Pending/retrying rows preserve their event bodies from retention cleanup. Retrying may deliver duplicates; receivers use `event_id` to deduplicate.

## Legal hold (new)

An active or released site-administered preservation rule.

| Field | Description |
| --- | --- |
| `id` | Database identifier. |
| `scope_type`, `scope_id` | Organization, user, or time range. |
| `from_time`, `until_time` | Optional inclusive time bounds when the hold uses a time range. |
| `reason` | Short administrator-supplied rationale. |
| `created_by`, `created_at` | Hold creator and activation time. |
| `released_by`, `released_at` | Nullable release provenance; release is a soft state transition, not deletion. |

**Validation**: Organization/user holds require a valid target. Time-range holds require `from_time <= until_time`. A matching active hold always wins over retention. Creation and release are audited.

## Integrity manifest (new append-only evidence)

An ordered record for each audit event, retained after event payload pruning.

| Field | Description |
| --- | --- |
| `sequence` | Monotonic event sequence used to detect missing or reordered manifest records. |
| `event_id` | Stable event UUID. |
| `payload_digest` | Digest of canonical immutable event data. |
| `previous_digest`, `entry_digest` | Hash link to the preceding manifest entry and this entry. |
| `payload_pruned_at` | Nullable timestamp marking expected retention removal of the corresponding event body. |

**Validation**: Verify sequence continuity, hash links, event-to-manifest presence, and payload digest when the body remains. A missing event body without `payload_pruned_at` is reported as missing; a retained body with a digest mismatch is reported as altered. Append event and manifest rows in the same transaction while conditionally advancing a shared chain head; retry transaction conflicts to preserve a single order across supported databases. Retention removes event bodies while preserving the manifest evidence needed for verification.
