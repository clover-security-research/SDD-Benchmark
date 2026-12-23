# Research: Import History into an Existing Organization

## Existing import architecture

**Decision**: Reuse source-format parsing and conversion routines under `zerver/data_import/`, then apply the normalized source data through a new additive importer scoped to the destination `Realm`.

**Rationale**: `zerver/actions/data_import.py::import_slack_data` and the management conversion commands call the source converters, while `zerver/lib/import_realm.py::do_import_realm` imports a complete realm with ID remapping, bulk table insertion, and realm-creation assumptions. The latter cannot safely merge into a live realm. The existing `docs/production/export-and-import.md` and source-specific help pages describe new-organization flows.

**Alternatives considered**: Reuse `do_import_realm` with a target realm; rejected because its whole-realm table and identity assumptions conflict with preserving existing realm rows. Duplicate each source parser; rejected because it would fork mature parsing and formatting behavior.

## Target-realm message and identity writes

**Decision**: Build a dedicated target-realm apply path that maps case-insensitive real email addresses and channel names to destination records, uses existing Zulip account/channel creation actions where their side effects can be disabled or safely avoided, and writes imported messages through an import-only low-level path in bounded batches.

**Rationale**: Normal message sending can create notifications, mentions, unread state, and edit-history rows, which FR-022 prohibits. Source conversations must also resolve to existing direct-message recipients and destination channels. Batch-level checkpoints are needed for large imports and worker redelivery.

**Alternatives considered**: Send each converted message with the public message-send flow; rejected because ordinary side effects violate the feature contract. Wrap a whole import in one database transaction; rejected because one million messages create unbounded transaction, lock, and recovery costs. Use one opaque JSON conversion result without mapping checkpoints; rejected because it is hard to resume and audit safely.

## Import lifecycle, queueing, and scheduling

**Decision**: Persist every import and lifecycle transition in PostgreSQL. Commit lifecycle changes before enqueueing immediate work with `queue_event_on_commit(high_latency_queue_name(), event)`. Persist future `scheduled_at` values and dispatch due imports with a periodic due-job/recovery mechanism; workers must re-read and lock the row, then treat terminal or already-started deliveries idempotently.

**Rationale**: `zerver/views/realm_export.py` and `zerver/actions/realm_export.py` provide typed endpoint, durable transaction, notification, and high-latency queue patterns. `zerver/worker/deferred_work_high_latency.py` handles jobs that can take minutes. Queue events are immediate dispatch and do not durably represent future run times, so scheduled imports need a database-backed due-work source.

**Alternatives considered**: Put a future import event directly on RabbitMQ; rejected because queue timing is not the durable source of truth. Reuse the existing preregistration metadata and `import_slack_data` lifecycle; rejected because they create a new organization and are specific to onboarding. Use an in-memory timer; rejected because it loses scheduled work on process restart.

## Permission and feature availability

**Decision**: Add an organization permission-group setting for history-import managers, defaulting to the existing Administrators system group, and authorize every read or mutation against current owner/group membership. Gate the feature independently with a server-level enablement setting that defaults off for self-hosted installs and is enabled in Zulip Cloud configuration.

**Rationale**: `Realm` permission-group fields and `UserProfile.has_permission`/`user_has_permission_for_group_setting` are established patterns. Existing `MAX_WEB_DATA_IMPORT_SIZE_MB` controls the create-new-organization Slack flow and should not implicitly enable this distinct feature. Owners must always retain access regardless of the selected group.

**Alternatives considered**: Reuse `require_realm_admin`; rejected because the configured manager group may include non-admin members. Reuse the existing realm-import feature switch; rejected because it conflates onboarding imports with imports into live organizations. Store a list of user IDs; rejected because group membership must immediately grant or revoke access.

## Preview, approval, and audit state

**Decision**: Store preview counts and source-to-destination mapping snapshots on the import record or related rows, including source channel identifiers, destination match IDs, identity matches, exclusions, and source archive fingerprint. Model approval and scheduling as explicit lifecycle state and record each significant transition in organization audit history.

**Rationale**: The preview must be reviewable before submission; owner approval and scheduling must remain attached when a link to the same archive is refreshed; and audit requirements name actor, import identity, and available counts. A saved mapping snapshot ensures the reviewed selection is the selection applied.

**Alternatives considered**: Recompute the mapping silently at run time; rejected because destination state may change after approval and the user must approve the actual selection. Store only aggregate counts; rejected because channel exclusions and matches need durable source identities. Overload `REALM_IMPORTED`; rejected because that event represents whole-realm imports.

## Archive and file retrieval security

**Decision**: Accept only HTTPS URLs, stream downloads into private temporary storage with explicit time, size, and retry bounds, validate every resolved destination and redirect to reject loopback, link-local, and otherwise disallowed addresses, and revalidate DNS/redirect targets throughout the request. Permit customer-hosted file stores by hostname; any destination resolving to a private/internal address must be explicitly allowlisted by the self-hosted server operator or Zulip Cloud operations. Store source credentials as authenticated encrypted data using a deployment-secret-derived key; never place credentials in queue payloads, logs, previews, audit records, or notifications. Delete credentials and temporary source data at terminal states. When a refreshed link is claimed to reference the same archive, compare a content fingerprint before retaining approval, schedule, and preview.

**Rationale**: The feature accepts manager-provided archive and customer file-store URLs and may hold source access tokens until scheduled execution. These are privileged server-side fetches and secrets. A URL disappearing must not result in silent partial history; an individual attachment failure remains a counted per-file outcome.

**Alternatives considered**: Allow arbitrary HTTP(S) requests; rejected because it permits SSRF and credential disclosure. Trust the initial DNS result across redirects; rejected because a redirect or DNS rebinding can target internal services. Reject every private destination without an operator exception; rejected because it would prevent customer-hosted stores on private networks from being used safely. Store credentials in plaintext or RabbitMQ events; rejected because those surfaces are durable or broadly logged. Bind refreshed links to URL string only; rejected because signed links can change while the archive content remains the same.

## Settings UI and interface contract

**Decision**: Add an organization-settings import-history section modeled on the data-export UI (`web/src/settings_sections.ts`, `web/src/settings_exports.ts`) and the realm-export endpoints. Define browser-facing authenticated JSON contracts in `contracts/history-import-api.md`; document and expose supported public API methods only if implementation explicitly makes these endpoints available to API clients.

**Rationale**: The feature is an owner/manager workflow, not a command-line integration. Existing data-export code provides patterns for status lists, events, permission-gated operations, and high-latency work.

**Alternatives considered**: Extend the registration Slack import page; rejected because it is tied to new organization creation. Automatically announce completion to the whole organization; rejected by FR-029. Expose source credentials through an API/event response; rejected because they are sensitive and are not needed after submission.

## Documentation and verification

**Decision**: Update the operational import/export documentation and the Slack, Mattermost, and Teams import help articles when implementation lands. Validate lifecycle transitions, permission revocation, redelivery, scheduled execution, source parsing, identity/channel mappings, suppressed message side effects, attachments, and UI flows with targeted backend and frontend test suites.

**Rationale**: Existing help articles currently teach a new-organization import, while this feature adds a separate destination workflow. Zulip's `AGENTS.md` calls for relevant automated coverage and manual UI verification.

**Alternatives considered**: Replace existing import instructions with the new flow; rejected because the existing new-organization import remains supported and unchanged.
