# Phase 0 research — Workspace Vault

## Export isolation and inventory

**Decision.** Implement a dedicated DRF resource and Celery worker. Use a conditional PostgreSQL unique constraint on workspace for queued/running manual exports, catch admission conflicts and return the winning active job. Queue work after commit, use leases for worker recovery and isolate each build attempt's chunks. Enumerate rows in a read-only repeatable-read transaction, ordered by stable primary keys. Spool bounded chunks and their inventory from that snapshot. Record immutable asset versions or expected byte digests and abort if the source bytes cannot be verified. Finalize only when the complete job/attempt inventory matches, using a conditional state transition.

**Rationale.** The issue export endpoint and worker in `apps/api/plane/app/views/exporter/base.py` and `apps/api/plane/bgtasks/export_task.py` implement project-facing report formats, an in-memory ZIP and different download semantics. `FileAsset` has workspace, project, issue, comment, page and polymorphic references. Each supported entity needs explicit ownership, live-ancestor, relationship and export-field rules, including join tables and document references. Unknown relationships must fail validation. Global users are represented by identity references.

**Alternatives considered.** Independent per-chunk ORM reads could mix revisions. An unrestricted database dump could expose other tenants, user secrets or deleted ancestors.

## Scheduling, storage and expiry

**Decision.** Use a periodic UTC dispatcher and expiry reconciler registered in `apps/api/plane/celery.py`, backed by the existing database beat scheduler. Claim due schedules transactionally and deduplicate by schedule and due instant. Snapshot destination revision and retention per run. Give each completed archive an immutable private workspace-prefixed random key. Use `S3Storage.generate_presigned_url` with attachment disposition and an explicit ten-minute lifetime. Lock the archive row for issuance/reuse. Issue ten-minute links while retained and reuse them across devices. Enforce the archive deadline independently on the read path, including requests presenting a still-valid signature. For S3 require a time-conditioned object read policy or a Plane-managed storage gateway enforcing the deadline before serving ranged reads. Reconcile physical deletion at the deadline. Reconcile deletion failures and remove private incomplete chunks independently. Never target the customer's delivery key during cleanup.

**Rationale.** `apps/api/plane/settings/storage.py` already supports presigned GETs. The legacy exporter uses a seven-day URL. The separate archive and delivery outcomes allow retrying delivery without rebuilding or extending retention.

**Alternatives considered.** Per-request signing breaks cross-device reuse. A periodic cleanup alone leaves a window for expired downloads. Applying expiry to destination buckets changes customer ownership.

## Public-network delivery and URL intake

**Decision.** Build on `apps/api/plane/utils/url_security.py` single-hop pinned transport with mandatory HTTPS for Vault. Use no webhook host or IP allowlist exceptions. Require globally routable unicast for every A and AAAA answer, including the underlying IPv4 address of mapped addresses. Validate all resolved addresses, TLS hostname and actual connection target on every hop and retry. Apply byte, duration and redirect limits during streaming. Strip credentials on origin change and refuse authenticated delivery redirection to a different origin. For S3-compatible uploads, sign for the configured origin with scoped credentials and submit each signed multipart operation over that transport. Use the same boundaries for GCS resumable upload sessions. Give the HTTPS receiver an archive identifier for idempotent delivery. Keep protected credentials in a destination-scoped secrets provider and store a versioned reference.

**Rationale.** The existing webhook worker uses pinned requests. Default SDK retries, redirects and resumable-session URLs require validation at connection time, beyond endpoint configuration checks. Pinned public routes are required even for customer-operated storage.

**Alternatives considered.** Passing a prevalidated hostname straight to an SDK permits a second resolution. An unrestricted forwarding proxy would also weaken destination credential isolation.

## Activity and webhook integration

**Decision.** Write issuance/download history through an explicit field allowlist, preserving route/path and query names while masking secret values. Store a protected cached link separately. Commit a unique completion event with the archive pointer and service delivery job. Extend workspace webhook subscriptions/dispatch for `export.completed` using bounded allowlisted payloads and existing delivery/signing conventions from `apps/api/plane/bgtasks/webhook_task.py`. Make retries identifiable by stable event ID. Attribute service bytes to source workspace and track schedule adoption by eligible cohort.

**Rationale.** The generic model event dispatcher and its webhook logs consume serialized data. Deliberate event serialization prevents the archive link, key material or customer credentials entering webhook payloads, logs or activity.

**Alternatives considered.** Serializing job/status responses into audit logs would copy bearer URLs. Enqueuing the event independently of finalization could lose a completion notice.

## Identity, grants and target authority

**Decision.** Share the workspace creation policy and creator membership logic in `apps/api/plane/app/views/workspace/base.py`. Resolve identities against verified `User.is_email_verified` email and a configured issuer-to-provider binding with `Account.provider_account_id` in `apps/api/plane/db/models/user.py`. Both matches must agree when both exist. Resolve each role and its effective grants using target-side Grants delegation checks before publication. Queue invitations for unmatched verified identities only after validating their role. Keep archive-local identity references distinct from user IDs and omit credentials and provider tokens.

**Rationale.** The checkout models built-in membership and invitation roles as integers. Custom grants and trusted issuer resolution require the sibling Grants/identity integration. Gate restoration if the required adapter or policy is unavailable. Explicitly authorize on the named target before fetching, then recheck under the publication transaction with the target and authority records locked.

**Alternatives considered.** Global user ID matching loses cross-instance identity. Copying numeric role values cannot express custom roles or verify delegation.

## Archive trust and recovery

**Decision.** Integrate established streaming authenticated encryption, signature verification and a configured key-management service. Use per-workspace versioned data keys wrapped independently for workspace access and platform recovery. Bind manifest, directives, inventory, source and envelope metadata to trusted source signing identity. Pin accepted formats, source issuers and key references in deployment trust configuration. Require independently verified source authorization for cross-instance decryption and source-customer approval for platform recovery. Audit each recovery attempt.

**Rationale.** The helper in `apps/api/plane/license/utils/encryption.py` protects instance settings using Django's secret. It supplies neither portable source provenance nor independent workspace and recovery authority. Gate rollout on provisioned providers and key rotation/retention through archive lifetime.

**Alternatives considered.** An archive-supplied trust anchor or shared installation secret cannot establish customer-specific authority.

## Restore isolation and transforms

**Decision.** Stream verified records and bytes into job-private staging with bounded member count, expanded size and workspace quotas. Compare digests of exact decompressed entity streams and asset contents before transformations. Permit only unique canonical relative regular asset members. Resolve references through typed mappings, including rich-text references. Clone allocates fresh domain IDs. Migration binds source workspace root to named target and preserves imported record IDs, checking collisions including soft-deleted rows. Determine generated UUIDs/time once per job to support retries. Compile manifest helpers into a bounded acyclic expression tree with explicit input/output schemas. Convert grants solely via the authority adapter.

**Rationale.** `apps/api/plane/db/models/asset.py` contains multiple parent pointers, polymorphic references and a storage key. Generate target-owned immutable keys and verify staged bytes before publishing DB pointers. A single Django transaction publishes domain rows, invitation/outbox entries and final job state, retaining creator administration. Sweep unreferenced staging on failure or worker loss.

**Alternatives considered.** Direct extraction, arbitrary Python evaluation and per-table commits cannot enforce confinement, bounded execution or all-or-nothing visibility.

## App permissions and member navigation

**Decision.** Use the existing session API under `/api/` and scoped querysets. Require active workspace membership even for read-only guests. Require exact workspace admin or the relevant Grants authority for settings and migration. Provide a member-accessible job page outside workspace settings and keep admin management in settings. Use React Router, a typed service client and MobX for polling persisted jobs.

**Rationale.** The existing exports settings page excludes guests. The similarly named WorkSpaceAdminPermission also accepts members. Neither boundary alone implements the two access levels required by Vault.

**Alternatives considered.** Reusing the settings route for every journey would prevent some authorized members from retrieving a backup.
