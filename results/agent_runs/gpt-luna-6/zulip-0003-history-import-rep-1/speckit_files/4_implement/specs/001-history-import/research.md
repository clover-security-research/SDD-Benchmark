# Research: History Import into an Existing Organization

## Decision 1: Reuse source conversion, create a separate existing-realm writer

**Decision**: Keep Slack, Mattermost, and Teams archive parsing and source-specific conversion in `zerver/data_import/{slack,mattermost,microsoft_teams}.py` and shared utilities in `import_util.py`. Add a merge-oriented import path that explicitly maps converted users, channels, recipients, messages, reactions, and attachments into the selected existing `Realm`. Do not call `zerver.lib.import_realm.do_import_realm()` for this feature.

**Rationale**: The converters already encode established behavior for names, roles, threads, memberships, reactions, and file links. The generic realm importer is a full restore: it creates a new realm, globally remaps imported IDs, and bulk loads realm-wide tables. Reusing it unchanged would violate the central requirement to merge into the current organization and risks overwriting or duplicating existing state.

**Alternatives considered**: Fork each source converter for a new mode (duplicates source-specific conversion rules); extend the full-realm importer with merge behavior (couples incompatible full-restore and merge semantics); import into a temporary realm and copy records (adds another full data copy and difficult cross-realm ID remapping).

**Repository evidence**: `zerver/data_import/slack.py`, `mattermost.py`, `microsoft_teams.py`, `import_util.py`, and `zerver/lib/import_realm.py`; see also [export and import documentation](../../docs/production/export-and-import.md).

## Decision 2: Persist a realm-scoped import lifecycle and checkpoints

**Decision**: Add a `HistoryImport` model with realm, manager, source/archive metadata, preview, excluded source-channel identifiers, approval state, schedule, phase/progress counters, timestamps, and final or partial summary. Model lifecycle transitions explicitly. Store the last committed source batch/checkpoint so queue redelivery can resume without reapplying committed writes. No completed-import rollback is provided.

**Rationale**: Preparation, approval, scheduled starts, link refreshes, multi-hour processing, status display, and failure reporting must survive web requests, worker restarts, and queue redelivery. Existing `PreregistrationRealm.data_import_metadata` is specific to new-organization registration and is not a suitable long-lived record for merges into existing realms.

**Alternatives considered**: Keep state in session or queue messages (not durable and unsuitable for status); reuse preregistration JSON (wrong lifecycle and realm ownership); keep only a current job row without checkpoints (makes redelivery prone to duplicate writes).

**Repository evidence**: `zerver/models/prereg_users.py`, `zerver/actions/data_import.py`, and idempotency handling in `import_slack_data()`.

## Decision 3: Run archive preparation and imports asynchronously

**Decision**: Enqueue prepare/apply work with `queue_event_on_commit` on the high-latency deferred-work path. Queue messages carry a `HistoryImport` ID and operation/control fields only; workers reload authoritative state and protected secrets. Use durable due-time polling for scheduled imports, following the long-running command pattern in `zerver/management/commands/deliver_scheduled_messages.py`; claim due rows safely before enqueueing so multiple server processes cannot start one import twice.

**Rationale**: Imports can take hours and must report progress without holding a web request open. Zulip already uses RabbitMQ deferred workers for expensive operations, while its scheduled-message runner confirms that time-based actions need a durable database source of truth. RabbitMQ itself is not used as the only schedule store.

**Alternatives considered**: Run work in a request (timeouts); place secrets or full state in queue payloads (persistent message leakage and stale state); use only an in-memory timer (lost on process restart); reuse the scheduled-message model (its semantics are message delivery, not import lifecycle).

**Repository evidence**: `docs/subsystems/queuing.md`, `zerver/lib/queue.py`, `zerver/worker/deferred_work_high_latency.py`, and `zerver/management/commands/deliver_scheduled_messages.py`.

## Decision 4: Follow group-permission settings for import managers; keep owners as an independent authority

**Decision**: Add a realm permission-group setting, defaulting to the Administrators system group and allowing the NOBODY group. Owners always retain management/approval authority independently of this group. Import-manager access is checked on every backend operation; only owners can approve or decline imports started by a non-owner. Use the standard realm permission setting lifecycle, audit logging, event serialization, and frontend group-setting UI.

**Rationale**: Zulip already stores organization permission settings as `UserGroup` foreign keys, validates changes centrally, broadcasts settings, and records audit logs. A separate hard-coded role check would not support the configurable group required by the spec. Rechecking on the server prevents UI visibility from becoming an authorization boundary.

**Alternatives considered**: Hard-code administrators (does not allow the owner-selected group); use user-group membership only and omit owners (owners must always retain control); authorize only in page rendering (does not protect JSON actions).

**Repository evidence**: `Realm.REALM_PERMISSION_GROUP_SETTINGS` in `zerver/models/realms.py`, `zerver/views/realm.py`, `zerver/actions/realm_settings.py`, and frontend setting definitions in `web/src/group_permission_settings.ts` and `web/src/settings_config.ts`. `can_manage_billing_group` is the closest group-setting precedent.

## Decision 5: Make archive URL fetching a constrained downloader and verify refreshed links

**Decision**: Uploads use Zulip's existing tus upload path and `MAX_WEB_DATA_IMPORT_SIZE_MB` size limit. Link-sourced archives are fetched by a dedicated downloader into a restricted temporary directory, never into normal user-upload storage. Require HTTPS, stream with explicit time and size bounds, reject loopback/private/link-local/reserved destinations, and repeat destination validation for DNS resolution and every redirect. Compute and retain a SHA-256 archive identity during preparation; if a manager refreshes a URL before start, verify the fetched bytes match that identity before preserving the preview, approval, and schedule.

**Rationale**: Current import code has streamed source-file helpers but no general archive-by-URL feature or SSRF-safe arbitrary URL validator. The archive link is controlled by an organization user but is still an outbound server request and could otherwise target internal services or change to different data after approval. A temporary staging file enables existing archive parsers while keeping the archive out of Zulip's user upload namespace.

**Alternatives considered**: Store a link and fetch it with generic `requests.get` (does not address SSRF or redirect changes); cache the archive in normal user-upload storage (unnecessary and exposes it to unrelated upload semantics); preserve state on user assertion alone when refreshing a link (does not prove the bytes are unchanged).

**Repository evidence**: `zerver/data_import/import_util.py` has retrying streamed attachment downloads but not a general safe archive-link intake; `zerver/views/tusd.py` applies the web import size cap; current upload handling uses random unguessable upload identifiers.

## Decision 6: Encrypt credentials and archive URLs at rest and keep them out of logs and queue events

**Decision**: Store provider credentials and signed archive URLs only as authenticated ciphertext in the `HistoryImport` record, encrypted with AES-GCM using a domain-separated key derived from the configured Django `SECRET_KEY` and a per-value nonce. Track an encryption format version. Never return plaintext in JSON, logs, progress summaries, or queue messages. Clear ciphertext when it is no longer required: on completion, failure, decline, or cancellation. If key rotation makes a pending import unreadable, fail closed and require credentials/link refresh.

**Rationale**: The current new-realm Slack importer stores its token in preregistration JSON and queue event data, but that legacy pattern does not satisfy FR-028. The repository already depends on `cryptography` and uses `AESGCM` in the authentication flow. Imports are short-lived; binding encryption to the server secret avoids introducing a separate key-configuration dependency while ensuring ciphertext is not useful without the server's secret. Domain separation and versioning keep this use isolated and make key rotation behavior explicit.

**Alternatives considered**: Store plaintext (violates FR-028); copy legacy preregistration storage (not protected and wrong lifecycle); put secrets in RabbitMQ events (events may persist and be logged); introduce a separate per-install encryption setting immediately (strong separation but adds self-hosted provisioning and Cloud secret-management work without an existing generic encrypted-field convention).

**Security review**: Review key derivation, authenticated decryption, logging/redaction, lifecycle cleanup, backup exposure, and key-rotation behavior before implementation ships. Never log source access tokens; existing `import_slack_data()` logging of the legacy token must not be copied.

## Decision 7: Apply converted data in bounded transactions without user-visible send side effects

**Decision**: Resolve matching people by normalized case-insensitive real email; preserve matched profile/settings and deactivation, elevating role only per the specified higher-role mapping. Resolve channels case-insensitively, preserve matched channel settings, and create only unmatched channels. Create history message rows and read `UserMessage` rows through bulk import primitives, not ordinary message-send actions; omit mention and wildcard-mention flags. Keep each committed write batch and its checkpoint atomic. Failed attachment fetches preserve source links and increment a summary counter without failing the message batch.

**Rationale**: Existing bulk import primitives avoid notifications, edit-history events, and normal live-message send behavior. Existing historical `UserMessage` helpers may set mention flags, so the merge path must deliberately write imported messages as read with no mention flags. Batch checkpoints bound transactions and enable safe retry at million-message scale.

**Alternatives considered**: Use normal message send actions (would trigger user-facing behavior); import the full converted realm (not scoped to existing data); update profiles or existing channel settings from the source (contradicts the spec); fail an entire import on one inaccessible file (contradicts FR-025).

**Repository evidence**: `zerver/lib/import_realm.py` has bulk model import primitives; `zerver/data_import/import_util.py#build_usermessages` shows the mention-bit caveat; `zerver/lib/upload.py` and import utilities provide file storage and sanitization helpers.

## Decision 8: Use a separate rollout setting from the archive upload limit

**Decision**: Add `HISTORY_IMPORTS_ENABLED` as a server-level feature switch. Zulip Cloud explicitly enables it. Self-hosted defaults to disabled in 13.0, can opt in through the setting, and the default is flipped to enabled in 13.1. Keep `MAX_WEB_DATA_IMPORT_SIZE_MB` dedicated to upload size; a disabled or small upload allowance must not disable HTTPS-link imports.

**Rationale**: Existing `is_realm_import_enabled()` equates legacy new-realm import availability with a nonzero upload limit. FR-029 requires a separate rollout policy for existing-realm imports and different defaults by deployment/release.

**Alternatives considered**: Reuse `is_realm_import_enabled()` (incorrectly ties product rollout to archive size); make the feature always available on self-hosted installations (contradicts the 13.0 opt-in period); expose the flag as an organization-level setting (owners could not enable a feature their server has disabled).

**Repository evidence**: `zerver/context_processors.py#is_realm_import_enabled`, `zproject/default_settings.py`, and `zerver/views/tusd.py`.

## Decision 9: Treat case-colliding source channel names as a preview conflict

**Decision**: Normalize source and destination channel names case-insensitively before building the destination map. If multiple source channels collide under that normalization and would create an ambiguous destination, identify the conflict in preview and require the manager to exclude all but one before submission. Do not auto-rename channels or silently combine conflicting source channels.

**Rationale**: Zulip channel names are matched without case sensitivity in the feature spec, while a source export may contain names that cannot coexist in Zulip. Silent renaming or merging could combine private and public history or change expectations about where messages land.

**Alternatives considered**: Automatically append suffixes (changes source names without an approved rule); merge all colliding history (can combine channels with different privacy/membership); let the writer fail after approval (late and confusing).

## Decision 10: Define only internal application contracts

**Decision**: Add authenticated internal JSON routes and a web page for list/create/preview/submit/approve/decline/edit schedule/refresh link/cancel/status/welcome actions. Document them in a feature-local contract for the web client and backend. Do not publish them in `zerver/openapi/zulip.yaml` as public API endpoints in this feature.

**Rationale**: The feature is an organization-administered web workflow, and Zulip's existing data-export/import controls use internal application routes. The user does not ask for public API support.

**Alternatives considered**: Add public REST API operations (widens authentication, compatibility, and changelog scope beyond the requirement); use only frontend state without typed backend contracts (leaves authorization/state rules ambiguous).

## Remaining implementation-time checks

The specification resolves the product decisions needed for this plan. Implementation should still verify converter output details against current fixtures, message insertion behavior against recipient and message uniqueness constraints, and migration ordering against the active branch. These are code-level verification tasks, not unresolved product clarifications.
