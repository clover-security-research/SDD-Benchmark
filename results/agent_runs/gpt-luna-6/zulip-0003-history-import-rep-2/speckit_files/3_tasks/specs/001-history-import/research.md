# Research: History Import into an Existing Organization

## Decision: Adapt existing source converters, but use a new merge writer

**Decision**: Reuse parsing and source-specific conversion logic in `zerver/data_import/slack.py`, `mattermost.py`, `microsoft_teams.py`, their message conversion modules, and shared helpers in `import_util.py`. Stage the normalized output, map it against the target realm, and write through a new history-import service. Do not call `zerver.lib.import_realm.do_import_realm` for the target write.

**Rationale**: Existing converters already handle source roles, memberships, messages, threads, reactions, emoji, and attachment records. Their output format and the `do_import_realm` loader assume a full realm restore with new-realm setup and ID remapping. That loader is not safe for matching existing users/channels or preserving target realm settings.

**Alternatives considered**:

- Build three new parsers: rejected because it duplicates mature source-specific conversion behavior.
- Import into a temporary realm and merge database rows: rejected because IDs, settings, privacy, subscriptions, and existing conversations can collide, and the restore path may mutate realm-scoped data.

**Repository references**: `zerver/data_import/{slack,mattermost,microsoft_teams}.py`, `zerver/data_import/import_util.py`, `zerver/lib/import_realm.py`, and `zerver/management/commands/import.py`.

## Decision: Persist import lifecycle and mapping state in PostgreSQL

**Decision**: Introduce an organization-scoped `HistoryImport` record and normalized child records for source channels, people, messages, and file outcomes. Store preview and summary snapshots plus the current phase, counters, schedule, approval, archive identity, and checkpoint. Use unique source identifiers scoped to an import for idempotent retries.

**Rationale**: The flow spans approval delays, future schedules, worker restarts, progress polling, and potentially a million messages. Persisted state lets separate web and worker processes coordinate and recover safely. Message mappings prevent a redelivered batch from writing duplicate messages.

**Alternatives considered**:

- Keep all state in RabbitMQ events or process memory: rejected because queue delivery is at-least-once and state must survive restarts and schedule delays.
- Store the entire converted history in one JSON database column: rejected because it prevents bounded processing and makes updates, retries, and progress expensive.
- Reuse `RealmExport` or scheduled-message models: rejected because their status and lifecycle semantics are specific to exports and message delivery.

**Repository references**: `zerver/models/realms.py::RealmExport`, `zerver/actions/realm_export.py`, and `zerver/models/scheduled_jobs.py`.

## Decision: Use existing high-latency queue with resumable work units

**Decision**: Enqueue import lifecycle events through `queue_event_on_commit` to the existing high-latency deferred-work queue. Each worker invocation advances a bounded phase/batch, updates durable counters/checkpoints, and enqueues the next unit when needed. Claim due scheduled imports atomically from persisted status and schedule fields.

**Rationale**: Zulip already has RabbitMQ queue workers for expensive work and routes realm exports and Slack imports through its high-latency worker. Bounded resumable units give progress updates and make worker redelivery safe without monopolizing one consumer for a multi-hour run. An import-specific schedule is not a scheduled message.

**Alternatives considered**:

- Run conversion and all writes inside a web request: rejected due request timeouts and lack of durable progress.
- One multi-hour queue event: rejected because it has no batch checkpoint boundary and makes failures difficult to resume.
- Add a separate queue immediately: rejected because the current high-latency queue already exists; separate queue capacity can be considered if production load measurements show contention.

**Repository references**: `docs/subsystems/queuing.md`, `zerver/lib/queue.py::queue_event_on_commit`, `zerver/worker/deferred_work_high_latency.py`, `puppet/zulip/manifests/app_frontend_base.pp`, and `zerver/views/realm_export.py`.

## Decision: Use Zulip's existing realm permission-group framework

**Decision**: Add a `can_manage_history_imports_group` realm group setting, default it to the Administrators system group, and expose a `UserProfile` permission helper. Owners remain able to review and manage all imports regardless of the configured import-manager group. Apply record-level filtering and transition checks in every view/action.

**Rationale**: Organization permissions already support configurable groups and are synchronized to realm settings and client state. A separate ACL implementation would duplicate that framework and risk inconsistent authorization.

**Alternatives considered**:

- Hard-code import access to administrators: rejected because the specification requires an owner-configurable group.
- Use a separate role/permission table: rejected because it duplicates Zulip group permissions and makes settings integration inconsistent.

**Repository references**: `zerver/models/realms.py::REALM_PERMISSION_GROUP_SETTINGS`, `zerver/models/users.py::UserProfile.has_permission`, `zerver/actions/realm_settings.py::do_change_realm_permission_group_setting`, and `zerver/actions/create_realm.py::set_default_for_realm_permission_group_settings`.

## Decision: Write imported messages through a historical bulk path

**Decision**: Use a dedicated batch writer to set source `date_sent`, mapped sender, mapped channel or canonical DM recipient, topic, attachment state, and empty edit history. Create recipient `UserMessage` rows with historical/read flags. Sort each batch chronologically and make the source-to-target message mapping unique.

**Rationale**: Normal message send actions include notifications, event delivery, mention handling, bot triggers, unread state, and other current-time side effects. Historical imports must preserve original time and skip those effects. Existing historical UserMessage helpers and bulk insert paths provide relevant performance patterns.

**Alternatives considered**:

- Call normal message-send actions and suppress selected notifications: rejected because it is easy to miss side effects and normal send timestamps/validation are not intended for archival writes.
- Use the full-realm bulk loader: rejected because it assumes realm-level IDs and restore semantics.

**Repository references**: `zerver/lib/user_message.py::create_historical_user_messages`, `zerver/actions/message_send.py`, `zerver/lib/import_realm.py::_process_message_file`, `zerver/models/recipients.py::get_or_create_direct_message_group`, and `zerver/models/messages.py`.

## Decision: Preserve matched organization entities and merge deterministically

**Decision**: Match people using case-insensitive real email and channels using case-insensitive name. Keep target channel settings and matched user profile/settings. Map source roles through the source-specific mapping in the specification and only raise an existing role. Subscribe only users currently in a source channel. Map source DM participant sets to existing canonical Zulip DM recipients when available.

**Rationale**: These rules preserve organization identity and access configuration while placing imported content where users expect it. Deterministic mappings also make preview counts and retries consistent.

**Alternatives considered**:

- Update existing names, avatars, channel privacy, or settings from the source: rejected because it overwrites current organization state.
- Always create duplicate users/channels/conversations: rejected because the specification requires merge behavior and existing DM reuse.

**Assumption recorded for source deactivation**: Source-inactive/deleted people map to deactivated Zulip accounts, including when matched by email; no import may reactivate a deactivated Zulip account. This follows the edge-case acceptance scenario that the resulting account remains deactivated. Matched names, avatars, time zones, and settings remain unchanged.

## Decision: Retrieve files as an independent, retryable phase

**Decision**: Convert file references into staged work records, fetch them in a dedicated phase with source credentials where required, store successful downloads using the configured Zulip upload backend, and update message attachment links. After bounded retries, keep the source URL and report the unavailable file without failing the entire import.

**Rationale**: Existing converters already produce upload and attachment records, and Zulip has upload storage helpers. The specification explicitly permits individual file failures and requires a final summary. Isolating file retrieval prevents provider outages from aborting message import.

**Alternatives considered**:

- Make all file retrieval synchronous with message conversion: rejected because a slow/unreachable file host would stall the whole conversion and offer no independent retry/progress accounting.
- Fail the entire import on a missing file: rejected by FR-027.

**Repository references**: `zerver/data_import/import_util.py`, source importer upload helpers, `zerver/lib/import_realm.py::import_uploads`, and `zerver/lib/upload/__init__.py`.

## Decision: Protect archives, credentials, and outbound fetches

**Decision**: Store only a durable archive reference and checksum in the import record; stage bytes under temporary storage with cleanup. Encrypt linked-archive URLs and Slack/Teams credentials at rest only while pending work needs them, omit them from all client/event/log/audit data, and clear them at terminal state. Require HTTPS for archive links and apply bounded request/redirect/size/time limits to archive and remote-file fetches; reject loopback/private/reserved destinations after DNS resolution and on redirects.

**Rationale**: Import archives and provider tokens can contain organization-wide private data. Server-side URL retrieval also creates an SSRF boundary. Temporary staging and bounded retrieval minimize exposure and resource use while allowing approval and scheduling.

**Alternatives considered**:

- Store archive uploads permanently in normal user uploads: rejected because archives are sensitive temporary inputs and should have a dedicated retention/cleanup policy.
- Persist credentials in plaintext or queue events: rejected because database backups, logs, and queue inspection would expose tokens.
- Permit arbitrary URL schemes or unrestricted redirects: rejected because an administrator-supplied archive link must not become access to server-local or private-network services.

**Security implementation note**: The inspected code did not reveal a general-purpose encrypted model field. Implementation must define and test a narrow encryption helper backed by a server-configured secret, and document key rotation/backup behavior before storing provider tokens.

## Decision: Implement a server feature gate and rollout configuration

**Decision**: Add a server-level `HISTORY_IMPORTS_ENABLED` setting that gates UI, endpoints, and workers. Zulip Cloud sets it enabled by default. Self-hosted defaults remain disabled, with administrators able to opt in from the Server 13.0 rollout described in the final specification assumption; the 13.1 milestone remains the stated availability milestone.

**Rationale**: FR-031 requires server-controlled availability and distinct Cloud/self-hosted defaults. Reusing the web data import size setting would conflate two independent capabilities and make linked archives impossible to enable while upload imports are disabled.

**Alternatives considered**:

- Reuse `MAX_WEB_DATA_IMPORT_SIZE_MB`: rejected because this feature supports linked archives with no web upload limit and has a separate rollout policy.
- Gate only the UI: rejected because workers and direct requests must also enforce availability.

**Repository references**: `zproject/default_settings.py`, `zerver/context_processors.py::is_realm_import_enabled`, and current settings handling for imports.

## Decision: Use internal webapp JSON contracts; no public API surface

**Decision**: Define internal JSON operations for create/preview, update exclusions, submit, approve/decline, schedule/link refresh, cancellation, status listing, and explicit announcement. Apply authorization and feature-flag checks server-side. Do not add public OpenAPI endpoints in this release.

**Rationale**: The specification defines an organization settings experience and does not require external API clients. Existing realm export webapp endpoints provide the closest pattern for asynchronous admin settings operations.

**Alternatives considered**:

- Publish a versioned public REST API: deferred because API client requirements, compatibility promises, and documentation are outside the feature specification.
- Put all lifecycle data in frontend-only state: rejected because approval and processing are asynchronous and must be server-authoritative.

**Repository references**: `zerver/views/realm_export.py`, `zproject/urls.py` realm export routes, `web/src/settings_exports.ts`, and realm settings views/actions.

## Decision: Update the help center source articles

**Decision**: Add the required existing-organization history import article and link to it from the Slack, Mattermost, and Teams import articles where their current new-organization instructions apply. Preserve their existing full-realm import path for organizations that need to create a new organization.

**Rationale**: FR-033 explicitly requires the new article and source-article cross-links. `docs/documentation/helpcenter.md` is the repository's help-center writing and structure guide.

**Alternatives considered**:

- Replace the existing source import articles: rejected because their new-organization workflow remains supported.
- Add only in-app help text: rejected because the specification requires a titled help-center article.

**Repository references**: `docs/documentation/helpcenter.md`, `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx`, and `import-from-microsoft-teams.mdx`.

## Decisions made for underspecified behavior

- Archive-link refresh keeps the current preview and approval only if a refreshed link resolves to the same archive checksum; otherwise, invalidate the preview and require fresh review/approval. This prevents stale preview approval from authorizing different content.
- Preview channel/person mappings are snapshots for review. Revalidate target accounts, channels, permissions, archive checksum, and schedule at submission and immediately before the first write; if a mapping target disappeared or became invalid, pause for correction instead of silently redirecting content.
- Cancellation applies while an import is pending approval or approved/scheduled but not started. In-progress jobs finish the current durable batch and then stop only if an explicit future cancellation state is added; this release does not promise interruption or rollback of in-progress writes.
- No automatic organization-wide announcement is sent. The existing import manager and owners receive completion/failure summaries; an authorized user may initiate a separate announcement action.
- The constitution file is unfilled. No constitution-specific rules can be inferred; repository contribution instructions supply the applicable implementation and testing conventions.
