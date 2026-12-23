# Research: Compliance Export & eDiscovery

The constitution file is an unfilled template. Repository patterns and feature requirements are the applicable inputs.

## Capability and authorization

**Decision**: Store a realm-scoped compliance operator grant separately from UserProfile.role. Owners manage grants and realm enablement. Every compliance endpoint requires both the enabled feature and a current grant. Revocation or disablement immediately denies access but does not release existing holds.

**Rationale**: Zulip's role hierarchy is owner/admin/moderator/member/guest; a separate grant preserves separation of duties and existing role APIs. Add a dedicated check following require_realm_owner/require_realm_admin patterns.

**Alternatives**: Adding a global role changes hierarchy and role API semantics. Treating operators as admins grants unrelated authority.

References: zerver/models/users.py, zerver/decorator.py, zerver/views/users.py, zerver/views/realm_export.py, api_docs/roles-and-permissions.md.

## Automation credential

**Decision**: Create a compliance-only credential tied to realm and issuing operator, returned once, stored as a verifier, scoped to compliance routes, and revocable/expirable. Each request rechecks feature and issuing grant. Routine auth/polling creates no ordinary session/audit activity; substantive actions include operator and credential attribution.

**Rationale**: Zulip API keys authenticate as a full user or bot and lack general endpoint scopes; a regular bot token is not sufficiently restricted.

**Alternatives**: Service bot credentials grant ordinary bot API authority. Ordinary audit/session logging of polls conflicts with FR-020.

References: api_docs/api-keys.md, zerver/models/users.py, zerver/auth.py.

## Holds and retention

**Decision**: Model matter holds and custodian identity snapshots. Link covered stable message IDs to each hold. On hold placement, capture matching live and still-retained archived messages; on new messages, edits, and archive transitions, extend coverage. Make ordinary deletion, retention archiving, archive vacuum, attachment cleanup, and user deletion honor active coverage. Preserve edits/related evidence in archived records; release removes only that hold's coverage.

**Rationale**: zerver/lib/retention.py archives message and related rows, then later removes archive transactions and orphan attachments. ArchiveTransaction.protect_from_deletion is transaction-wide; stable message/hold links represent overlapping obligations independently. A snapshot preserves custodian identity after user deletion.

**Alternatives**: Keep messages live (would leave deleted content visible); rely only on transaction-level protection (cannot model distinct overlapping holds); invent a second archive layout (duplicates relations and diverges from importer format).

References: zerver/models/messages.py, zerver/lib/retention.py, zerver/actions/message_delete.py, zerver/management/commands/archive_messages.py, zerver/models/users.py.

## Scoped export

**Decision**: Extend zerver/lib/export.py with custodian, optional channel, inclusive UTC date, and watermark scope context. Include conversations in which a selected custodian participated, all participant messages for context, required user/conversation records, edit history, reactions, submessages, and attachments. Read live and held archived data. Bypass portability consent only in this compliance-authorized path. Valid empty scope is ready with zero records; missing required records produces incomplete state and no completed download link.

**Rationale**: do_export_realm/export_realm_wrapper already create Zulip-importable realm.json and related data, and zerver/lib/import_realm.py is the matching importer. Existing full-without-consent export is realm-wide and owner-authorized, not a reusable compliance endpoint.

**Alternatives**: New archive format duplicates import relationships. Reusing the current owner endpoint cannot represent this scope or permission boundary.

References: zerver/lib/export.py, zerver/lib/import_realm.py, zerver/views/realm_export.py, zerver/tests/test_realm_export.py.

## Jobs, retries, schedules

**Decision**: Persist jobs and interval runs in PostgreSQL, queue after transaction commit on a high-latency worker, and make processing idempotent. Keep export and delivery state separate. Persist attempt, retry time, safe error category, and outcome. Use capped exponential backoff with jitter and a periodic due-work scanner for interruption recovery. Do not advance a recurring interval until its export succeeds or is rerun successfully.

**Rationale**: RealmExport already queues durable export work. retry_event is immediate/bounded and does not provide durable backoff or interval accounting.

**Alternatives**: Synchronous export can exceed request limits; queue-only retries are not inspectable/recoverable; ScheduledMessage models user messages rather than export schedules.

References: zerver/views/realm_export.py, zerver/actions/realm_export.py, zerver/lib/queue.py, zerver/worker/deferred_work.py, docs/subsystems/queuing.md.

## Private storage and links

**Decision**: Add private compliance-artifact operations behind upload storage. Encrypt each bundle with a unique data key wrapped by a deployment-managed key. Never use the existing public realm-export fallback. Generate seven-day retrieval capabilities only after authorization; use authenticated download handling where storage cannot sign URLs. Delete ciphertext and wrapped key on expiry/deletion. Automatic expiry applies to undelivered bundles; delivered copies remain until explicit deletion per the spec's exception.

**Rationale**: Existing S3 export links may be signed, but fallback storage can be public and local storage returns a realm URL. These are not an unconditional private, expiring access guarantee.

**Alternatives**: Reuse current export URL unconditionally (privacy varies by backend); rely only on disk encryption (not enforceable by Zulip on every supported deployment).

References: zerver/lib/upload/base.py, zerver/lib/upload/local.py, zerver/lib/upload/s3.py, zerver/lib/upload/__init__.py.

## Customer destination validation

**Decision**: Encrypt destination secrets and mask them in responses/audit/notices. Require HTTPS, restrict redirects, bound connection/read time and response size, validate destination policy at connection time, and reject loopback/cloud metadata targets. Private/self-hosted endpoints require explicit deployment network policy or an operator-managed allowlist. Revalidate in workers. Use per-destination S3-compatible endpoints and credentials.

**Rationale**: There is no general delivery abstraction. A customer URL is an outbound network boundary; creation-time checks do not account for DNS changes/redirects. Supporting private destinations requires explicit policy.

**Alternatives**: Arbitrary URLs permit internal access; rejecting every private IP contradicts self-hosted support; unrestricted redirects can change the destination after validation.

References: zerver/lib/upload/s3.py, zerver/lib/upload/base.py, docs/subsystems/queuing.md.

## Compliance audit

**Decision**: Add an append-only, exportable ComplianceAuditEvent model. Record feature/operator changes, holds, export creation, successful delivery, download redemption, deletion, destination/schedule/credential changes, and material incomplete/failure outcomes. Include actor/operator and credential, matter, normalized scope, destination ID, job/hold, time, outcome; never store secrets. Omit routine credential auth and polling.

**Rationale**: RealmAuditLog is general activity and current export events identify only an export row. A dedicated trail can provide structured scope and actor data without routine poll noise.

**Alternatives**: RealmAuditLog.extra_data alone is not a dedicated exportable structured record. Logging polling conflicts with FR-020.

References: zerver/models/realm_audit_logs.py, zerver/actions/realm_export.py, zerver/tests/test_audit_log.py.

## Clarification resolution

No questions remain open. Defaults: active human grants are realm-local; holds cover authored messages and exports include conversation context; delivered local bundles remain until explicit deletion; valid empty exports complete; failed schedule intervals remain due until successful rerun.
