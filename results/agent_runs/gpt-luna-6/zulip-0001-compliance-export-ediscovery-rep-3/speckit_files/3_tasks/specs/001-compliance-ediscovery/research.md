# Research: Compliance Export & eDiscovery API

## Existing Zulip patterns

- Zulip is a Django 5.2.x application backed by PostgreSQL. Models live under `zerver/models/`, writes are organized in `zerver/actions/`, REST views use typed endpoints and `zproject/urls.py`, and long operations use the deferred-work queue.
- Existing whole-realm exports use `RealmExport`, `zerver/views/realm_export.py`, `zerver/actions/realm_export.py`, `zerver/lib/export.py`, the high-latency worker, and the upload abstraction. Those exports are administrator-oriented and have consent and size assumptions that do not satisfy this feature's scoped, consent-independent compliance export.
- Message deletion and retention move rows into archived tables through `zerver/lib/retention.py`. Archived content is vacuumed after `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` (30 by default). `ArchiveTransaction.protect_from_deletion` exists to protect archived content from that cleanup. Archived messages, reactions, submessages, user-message state, and attachment references have related archive representations.
- Existing users have broad API keys and ordinary role values in `UserProfile`; those are not compliance-only credentials or an appropriate place to grant this independent capability. Zulip's named user groups support group-based settings but do not represent the proposed dedicated compliance role.
- Existing S3 upload support uses boto3, and outgoing webhooks use the existing HTTP stack. Existing realm audit logs provide a general audit pattern, but the requested record must survive deletion of compliance jobs and bundles and include compliance-specific scope and destination data.
- The feature spec assumes a realm time zone for date-only ranges, but current `Realm` has no time-zone field. Date-time scopes will therefore use explicit ISO 8601 instants normalized to UTC; date-only values, if exposed, mean UTC calendar days with inclusive start/end semantics.

## Decisions

### 1. Keep compliance grants and records in a dedicated domain

**Decision**: Add a realm-level `compliance_exports_enabled` setting, default false; a dedicated owner-managed compliance access grant with `operator` and read-only `auditor` capabilities; and separate compliance models for holds, export jobs, delivery destinations/attempts, schedules, automation credentials, and audit events. Owners can grant/revoke access but do not gain compliance access implicitly. Compliance endpoints require both the feature setting and the relevant grant.

**Rationale**: Zulip's built-in `UserProfile.role` grants broad platform permissions, while named groups are not an authorization role for these workflows. A dedicated grant preserves separation from realm administration. The read-only auditor capability satisfies the external auditor scenario without granting hold, export, or destination mutation rights. A realm boolean gives the feature an explicit default-off control.

**Alternatives considered**: Add another `UserProfile.role` value (mixes unrelated authority into the global role model); use owner/admin decorators (violates the stated non-admin operator requirement); repurpose arbitrary named groups (requires bespoke membership policy and does not naturally express read-only auditor access).

### 2. Protect legal-hold messages through the existing archive lifecycle

**Decision**: Keep ordinary deletion semantics: held content removed from live conversations is moved into archived tables, but its `ArchiveTransaction` is protected until no active hold covers the custodian. Partition held messages into custodian-specific archive transactions before setting `protect_from_deletion`; when a hold is created, migrate still-retained archived messages for that custodian out of mixed transactions into a protected transaction in bounded batches. On release, unprotect only transactions linked to that custodian and only after the final hold is released. Preserve a custodian identity snapshot on the hold association so deleting the user record does not erase export interpretation.

**Rationale**: Zulip intentionally routes message deletion and retention through archival transactions, which retain related reactions, edits in message data, user-message rows, and attachment references and allow retention cleanup to remain bounded. Simply protecting a mixed archive transaction would retain messages from unrelated users beyond policy. Custodian-specific transactions avoid that data-retention leak. Releases do not directly delete content; normal cleanup may proceed after unprotection.

**Alternatives considered**: Leave held messages live (changes normal deletion visibility and does not protect manual deletes); set protection on existing mixed transactions (over-retains unrelated messages); duplicate message and attachment contents in a parallel hold store (duplicates complex Zulip archive semantics and creates divergence risk).

### 3. Resolve export scope from Zulip's message-recipient records

**Decision**: Use custodian `UserMessage`/`ArchivedUserMessage` participation records to identify channels and direct-message conversations in scope, including archived history still available to the server. A requested channel list intersects only channel coverage and never removes direct-message coverage. Within each selected channel or direct-message conversation, export all in-range conversation messages, including other participants' messages, as specified by the feature's conversation-context assumption. Include all message edit history, reactions, attachments, user records, and the configuration and context required by the bundle's importer. Normalize explicit date-time boundaries to UTC and validate the range before job creation.

**Rationale**: Recipient records represent which users received a message, including private conversations, while retaining the existing Zulip distinction between senders, channels, and DMs. They support historic participation better than current subscriptions alone. Zulip does not currently define a realm time zone, so UTC avoids an invented setting and gives stable inclusive date boundaries.

**Alternatives considered**: Export only custodian-authored messages (omits conversation context); use current subscriptions (misses historical channel participation); use sender-only queries (misses messages authored by conversation partners).

### 4. Use a versioned, partial logical bundle with a restore path

**Decision**: Produce a versioned archive with a manifest declaring scope, source realm/server version, included table/content counts, attachment inventory, and explicit omissions/errors. Reuse Zulip's logical export serializers where they fit, but add a compliance bundle importer for restoring a scoped bundle into a clean realm with ID/reference remapping. The exporter must stream/chunk data and only record `completed` if all required components and post-build manifest checks pass. A successfully processed empty scope is a complete empty bundle.

**Rationale**: Existing full-realm logical exports include organization-wide data, have migration side effects, and are not a safe substitute for a scoped eDiscovery bundle. SC-004 requires an actual clean-realm restore, not just a tarball that claims to be restorable. A manifest makes fidelity and known omissions inspectable.

**Alternatives considered**: Return the current `export_search` JSON/CSV output (does not include full metadata, private conversation state, or restore support); repurpose full realm export output (overshares out-of-scope content); ship an undocumented bundle with no importer (cannot validate SC-004).

### 5. Queue durable export jobs and schedule from persisted state

**Decision**: Persist a queued `ComplianceExportJob` and audit creation atomically, then dispatch its ID with `queue_event_on_commit` to the high-latency deferred-work worker. Make workers idempotent by job ID and write progress/status in the job. Persist recurring schedule cursors as the last successful run boundary; a failed export or delivery does not advance it. Dispatch due schedules from a periodic management command integrated with Zulip's existing deployment scheduler. Delivery attempts are separate rows with retry count, next-attempt time, response class, and sanitized failure detail.

**Rationale**: Existing queue patterns keep long exports outside HTTP requests; persisted jobs make job polling and restart/retry behavior explicit. Advancing from successful state prevents scheduled failures from skipping content.

**Alternatives considered**: Build synchronously in a REST request (request timeout and resource risk); rely only on an in-memory queue event (loses recoverability and idempotency); advance the incremental boundary at schedule dispatch (failed jobs can skip data).

### 6. Encrypt artifacts and secrets independently of ordinary upload exports

**Decision**: Introduce a compliance artifact storage interface that writes encrypted bundles to a private configured bucket or a private local directory with restricted permissions. Encrypt bundles before storage using authenticated encryption and a deployment-managed stable key distinct from user-provided delivery secrets. Do not fall back to the existing public-avatar-bucket export path. Serve downloads through an authenticated compliance endpoint that issues a short-lived fetch capability, records issuance as a download event, and can stream/decrypt or redirect to a short-lived private object URL. Encrypt S3 credentials at rest, redact them from API responses/audit/logs, and display automation token secrets only once while storing verifiers rather than plaintext.

**Rationale**: Existing `store_export_tarball` may use a public-read fallback and is not suitable for sensitive compliance artifacts. At-rest encryption and an application-mediated URL avoid exposing private bundle keys or unlogged ordinary exports. Separate encryption keys prevent rotation or misuse of delivery credentials from compromising artifacts.

**Alternatives considered**: Reuse ordinary realm export storage unchanged (does not guarantee private encrypted storage); store plaintext endpoint credentials in destination JSON (exposes secrets through DB/API/log paths); log only a generated public object URL (does not guarantee download authorization or audit).

### 7. Make customer delivery configurable but constrain outbound behavior

**Decision**: Support HTTPS webhooks and S3-compatible destinations with customer-supplied endpoint, region, bucket, and credentials. Permit RFC1918/private customer-hosted S3 endpoints required by the spec, but reject non-HTTPS webhook URLs, embedded URL credentials, link-local/cloud metadata destinations, and unsafe redirects; re-resolve and validate destination addresses when sending to mitigate DNS rebinding. Use bounded connection/read timeouts, retry with backoff, redact credentials and signed URLs from worker logs, and keep the bundle if delivery fails.

**Rationale**: The requirement explicitly includes reachable customer-hosted services such as MinIO, so rejecting all private addresses would make the feature unusable for a supported case. Blocking link-local metadata access, following redirects, or accepting plain HTTP would unnecessarily expose server credentials and internal services.

**Alternatives considered**: Allow arbitrary URLs and redirects (unbounded server-side request risk); permit only public cloud hostnames (does not satisfy customer-hosted S3 compatibility); require manual download only (does not meet delivery requirements).

### 8. Keep automation credentials distinct and compliance-scoped

**Decision**: Add revocable opaque compliance credentials with a non-secret identifier, hashed secret verifier, creator, capability set, and revocation time. Resolve credentials only on compliance routes using Zulip's HTTP Basic authentication shape (credential identifier as username, secret as password). Recheck that the associated operator grant and realm feature flag remain active on every request. Default tokens to export/job/delivery capabilities; audit-read access is granted only when requested and authorized. Do not create normal active-session/audit-list entries for routine token polling; write durable compliance audit events for material actions.

**Rationale**: Existing user API keys authorize the user's ordinary API surface and cannot provide the required scope boundary. Rechecking grants makes role revocation effective for already-issued credentials.

**Alternatives considered**: Reuse full user API keys (too broad); encode all scopes only in a long-lived signed JWT (revocation and operator access loss are harder to enforce); omit authentication events from all records (would also lose material compliance actions).

### 9. Use an independent compliance audit ledger

**Decision**: Write `ComplianceAuditEvent` rows in the same database transaction as each material action. Snapshot actor identity, action, matter, applicable scope, safe destination metadata, and timestamp; keep job/destination references nullable or non-cascading. Do not expose update/delete operations for audit events. Add paginated read and period-scoped export endpoints for operator/auditor grants. Audit events for access grant changes, hold/export lifecycle, delivery attempts/outcomes, download issuance, deletion, schedule/token management, and audit export are retained according to realm audit retention.

**Rationale**: The general `RealmAuditLog` is valuable for ordinary realm changes but tying the compliance trail to job or bundle rows risks deleting evidence when those rows are removed. Snapshotting non-secret details preserves an understandable history after cleanup.

**Alternatives considered**: Store audit only on export-job JSON (deletion removes evidence); add every detail to the generic audit schema (mixes retention/access semantics and complicates the dedicated audit API); write asynchronously to logs (no transactional guarantee or reliable API export).

## Resolved specification decisions

- Date-time boundaries use ISO 8601 with offsets and are normalized to UTC; inclusive date-only bounds, if accepted, mean UTC calendar days. There is no realm time-zone field in the current model.
- Channel participation is determined from historical user-message recipient records, and each matched conversation is exported in full for context. Optional channel filters do not narrow DMs.
- An additional read-only auditor grant is used for audit access so an external auditor need not have authority to create holds or exports.
- Customer-hosted RFC1918 endpoints are supported; link-local metadata endpoints and unsafe redirects are denied.
- Delivered bundle expiry follows an explicit realm policy if configured; undelivered bundles default to 30 days. Deleting job/bundle artifacts does not delete audit events.

## Unresolved risks to verify during implementation

- Hold creation and retention/deletion can race. Lock or recheck preservation state inside the same transaction that partitions and archives rows; add tests around concurrent hold creation, manual deletion, retention archive, and final release.
- Existing archive transaction batching is designed for regular deletion, not legal holds. The implementation must prove that protected transactions contain only custodian-scoped content and preserve attachments and related records without leaving stale references.
- The feature's restore requirement crosses export and import code. Do not ship `completed` state until the manifest check and clean-realm restore demonstrate fidelity.
- Delivery to private customer endpoints needs a documented server egress policy and careful address validation without blocking the supported MinIO/private-network deployment.
- The server-managed artifact encryption key needs stable deployment configuration and an operational rotation/recovery policy before customers can rely on stored bundles.
