# Phase 0 Research: History Import into an Existing Organization

**Feature**: `001-history-import` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below was decided from the specification and from reading this repository, and is recorded here in the Decision / Rationale / Alternatives format. Items marked **Needs confirmation** deviate from, narrow or add to the specification and should be confirmed with the PM and engineering lead; none of them blocks task generation.

Code references name files and symbols, not line numbers.

## What exists today

- **Converters** (`zerver/data_import/slack.py`, `mattermost.py`, `microsoft_teams.py`, shared helpers in `import_util.py`) turn a source export into a directory in Zulip's export format (`realm.json`, `messages-NNNNNN.json`, `uploads/`, `avatars/`, `emoji/`). They build users, channels, subscriptions, recipients, messages, `UserMessage` rows, reactions and attachments with placeholder IDs.
- **`do_import_realm`** (`zerver/lib/import_realm.py`) loads such a directory by creating a **new** `Realm`. It is one long function built on a module-global `ID_MAP`, `allocate_ids`, `re_map_foreign_keys`, `import_message_data` and `import_uploads`. It has no notion of an existing organization.
- **Self-serve Slack import at organization creation** (`zerver/actions/data_import.py` `import_slack_data`, `zerver/views/tusd.py` preregistration hooks, `MAX_WEB_DATA_IMPORT_SIZE_MB`, `IMPORT_TMPFILE_DIRECTORY`). The archive is uploaded through tusd, and a `deferred_work` / `deferred_work_high_latency` queue event carries the upload path and the Slack token.
- **Export organization page** (`RealmExport` in `zerver/models/realms.py`, `zerver/views/realm_export.py`, `zerver/actions/realm_export.py`, `web/src/settings_exports.ts`, `web/templates/settings/data_exports_admin.hbs`): a table of jobs with status, acting user and times, updated by `realm_export` events. This is the layout FR-045 points at.
- **Group permissions**: `Realm.REALM_PERMISSION_GROUP_SETTINGS` with `GroupPermissionSetting`; `can_manage_billing_group` is the closest precedent (default Administrators, no "everyone", changeable by owners only in `zerver/views/realm.py`).
- **Outgoing HTTP**: `OutgoingSession` (`zerver/lib/outgoing_http.py`) sends requests through the Smokescreen proxy in production, which refuses non-public destinations at connect time. In development, or when `[http_proxy] host` is blank in `zulip.conf`, there is no proxy and therefore no destination restriction. `puppet/zulip/manifests/smokescreen.pp` supports server-wide `allow_addresses` / `allow_ranges`. The converters' file downloads use `_data_import_session` (an `OutgoingSession`); their Slack and Microsoft Graph API calls use plain `requests.get` to fixed hosts.
- **Message identity**: message feeds, anchors, unread logic and the web client's message lists are ordered by message ID. IDs come from one server-wide sequence.
- **Direct messages**: all direct-message conversations, including 1:1, are `DirectMessageGroup` recipients (`get_or_create_direct_message_group` in `zerver/models/recipients.py`).
- **Version**: this checkout is `ZULIP_VERSION = "14.0-dev+git"`, `API_FEATURE_LEVEL = 526`. The spec's "Zulip Server 13.0 / 13.1" are PRD release names; the plan refers to "the release this ships in" and "the following minor release".

## R1. Overall architecture

- **Decision**: Three layers. (1) The existing converters, run unchanged in their logic against a locally stored copy of the archive, produce the usual converted directory. (2) A new package `zerver/lib/history_import/` computes an **import plan** from that directory plus the organization's current state, and applies it. (3) People, channels, subscriptions and role changes are applied through the existing action functions (`do_change_user_role`, `bulk_add_subscriptions`, the channel-creation helpers, and a user-creation path described in R10) so that events to connected clients, caches, license accounting and audit-log rows stay correct. Messages, `UserMessage` rows, reactions, attachments and uploads are bulk-loaded by a loader extracted from `import_realm.py`, with its ID map pre-seeded so that matched people and merged channels resolve to existing rows.
- **Rationale**: It keeps the converters' thread, reaction, emoji and starred handling exactly as the spec requires ("following the existing converters' rules"), keeps the new-organization flow untouched (FR-053), and avoids writing a second bulk message loader. Using action functions for the small, sensitive objects means the security-relevant writes go through code that already enforces Zulip's invariants.
- **Alternatives considered**:
  - *Call `do_import_realm` into a temporary organization and then move data across.* Rejected: creates a second organization, duplicates accounts, and moving messages between organizations has no existing support.
  - *Send each imported message through `do_send_messages`.* Rejected: it notifies, changes unreads, stamps the current time and is far too slow for SC-002.
  - *Parameterize `do_import_realm` with "existing realm" branches.* Rejected: the function assumes it owns every row it writes; branching it would put the new-organization flow at risk.
- **Consequence**: prep commits extract the message, reaction, attachment and upload loading steps of `do_import_realm` into functions that take the target realm and an ID map, with no behavior change and covered by the existing `test_import_export` suite.

## R2. Message ordering (spec Assumption 8, FR-034) — Needs confirmation

- **Decision**: Imported messages get new IDs allocated in order of original sent time across the whole import (the existing `sort_by_date` path of `get_incoming_message_ids`), and `date_sent` is the original time. This gives sent-time order in every conversation that has no messages before the import: all new channels, every topic that does not already exist in a merged channel (including `imported from <source>` on a first import), and every new direct-message conversation. Where the destination conversation **already has messages** — an existing direct-message conversation, or a topic of the same name in a merged channel — imported messages carry their original timestamps but appear **after** the existing messages, because their IDs are higher. The preview reports how many conversations are affected, and the help article explains it.
- **Rationale**: Interleaving would need imported messages to have IDs lower than existing ones. IDs are allocated from a server-wide sequence shared by every organization on the server, so there are no free lower IDs, and renumbering existing messages would break message links, clients' caches, `UserMessage` rows, reactions, edit history and every other reference, in a live organization, contrary to FR-048. The spec anticipates this ("if it cannot be met for merged conversations in this version, that needs a product decision").
- **Alternatives considered**: renumbering existing messages (rejected above); ordering feeds by `date_sent` (a change to the core message-fetch contract and to all clients, far outside this feature); importing merged direct messages into a separate conversation (not possible: a direct-message conversation is defined by its participants); refusing to merge direct messages (loses G3 for the most common case).
- **Impact on the spec**: User Story 3 scenario 5 and FR-034 are met for new conversations and not for conversations that already contain messages. This is the one known functional gap; it is surfaced in the preview and in tests as a documented limitation rather than silently accepted.

## R3. Outbound requests for archive links and files (FR-042, FR-044, SC-010)

- **Decision**: All requests History Import makes to a URL taken from user input or from an export go through one module, `zerver/lib/history_import/outbound.py`, which enforces a destination policy itself rather than relying on the proxy being configured:
  1. Scheme: `https` only for archive links; `http` or `https` for files referenced in an export.
  2. The hostname is resolved, and the request connects to the **resolved address that was checked** (the connection is pinned to it, with the original hostname used for TLS and `Host`), so a name cannot resolve to a permitted address for the check and a different one for the connection.
  3. An address is permitted only if it is publicly routable (after unwrapping IPv4-mapped and similar embedded forms), or falls in the administrator allowlist (R3a). Loopback, link-local (which includes cloud metadata services), unspecified and multicast addresses are never permitted, including through the allowlist.
  4. Redirects are not followed automatically. Each hop (maximum 5) is re-validated from step 1, and an archive link that redirects to `http` is refused.
  5. In production, permitted public destinations are still sent through `OutgoingSession` (Smokescreen), which checks again at connect time. Allowlisted internal destinations connect directly, because the proxy would refuse them.
  6. The session ignores environment proxy variables and `.netrc`, sets timeouts on connect and read, and streams bodies with a hard byte cap rather than trusting `Content-Length`.
  7. Nothing from a response body or headers is surfaced to users. Failures are reduced to a fixed set of reason codes (R13).
- **R3a. Administrator allowlist**: two server settings, `HISTORY_IMPORT_ALLOWED_INTERNAL_NETWORKS` (CIDR list) and `HISTORY_IMPORT_ALLOWED_INTERNAL_HOSTS` (exact hostnames), both empty by default, set only in `/etc/zulip/settings.py`. Organization-level users cannot see or change them.
- **Rationale**: Both the archive link and the file URLs are attacker-influenced (chosen by the import manager, or by whoever produced the export), and the import manager need not be an owner. The proxy alone is not sufficient because it is absent in development and can be disabled by configuration, and its existing `allow_ranges` option applies to every outgoing request the server makes (link previews, outgoing webhooks), which is broader than "hosts History Import may contact".
- **Alternatives considered**: direct connections with no restriction (the PRD's design; rejected in spec Assumption 1); proxy only (rejected above); validating the hostname's address once and then letting the HTTP library resolve again (leaves a resolve-twice gap); a hostname denylist (cannot cover names that resolve to internal addresses).

## R4. Where source credentials are sent (FR-041)

- **Decision**: A credential is attached to a request only when the request's scheme is `https` and its hostname **exactly equals** a member of a fixed per-source set: `slack.com` and `files.slack.com` for the Slack bot token; `graph.microsoft.com` for Microsoft Graph credentials. The decision is made per request by the outbound module from the final URL of that hop, never by the converter passing headers along. A redirect response to a credentialed request is followed only if the next hop is itself in the set; otherwise it is followed without credentials (files) or refused (API calls).
- **Rationale**: Exact matching avoids look-alike hosts such as `files.slack.com.example.net` or `evilslack.com`. Deciding inside the outbound module means a converter change cannot widen where a token goes.
- **Alternatives considered**: suffix matching on `.slack.com` (Slack serves customer-controlled content on other subdomains; not needed for the two endpoints used); sending the token with every file request (PRD reading, rejected in spec Assumption 2).
- **Note**: the existing new-organization flow fetches `files.slack.com` URLs without an `Authorization` header and stays that way (FR-053); the header is added only on the History Import path, per User Story 5 scenario 2.

## R5. Storing source credentials and archive links (FR-010)

- **Decision**: The Slack token or Graph credentials, and the full archive link (pre-signed links are themselves credentials), are stored in one encrypted field on the import's row, using authenticated symmetric encryption from the `cryptography` package already in `pyproject.toml`, keyed by a new server secret `history_import_secret_key` in `zulip-secrets.conf` (generated by `scripts/setup/generate_secrets.py`, like the other per-purpose secrets). The field is set to null in the same transaction that moves the import to completed, failed, cancelled or declined. Queue events and management-command arguments carry only the import's ID. API responses, events, Notification Bot messages, audit-log rows and logs never include the field; the API exposes only "credentials present: yes/no" and the archive link's hostname.
- **Rationale**: Database backups and replicas then do not contain usable tokens, and there is one place to audit for leaks.
- **Alternatives considered**: plaintext column (fails "stored protected"); deriving the key from `SECRET_KEY` (couples unrelated rotation); passing the token in the queue event as `import_slack_data` does (leaves it in RabbitMQ and, there, in logs).
- **Pre-existing issue found, not changed by this feature**: `import_slack_data` in `zerver/actions/data_import.py` writes `event["slack_access_token"]` to the `zulip.registration` log ("Starting Slack import from %s / %s"). That is in the new-organization flow, which FR-053 keeps unchanged in behavior; it should be fixed in its own small PR, as `AGENTS.md` asks for independently useful fixes.

## R6. Preview without copying a linked archive (FR-008, FR-016, SC-005)

- **Decision**: Archives are zip files for all three sources in this version (Slack's export zip; the `mmctl` export zip for Mattermost; a zip of the Teams export directory). For a link, the preview makes HTTP range requests: the end of the file for the zip central directory, then only the metadata entries it needs (Slack: `users.json`, `channels.json`, `groups.json`, `dms.json`, `mpims.json`; Mattermost: the leading team, channel and user lines of `import.jsonl`, stopping at the first post; Teams: the `users/` and team metadata entries). People data that an existing converter takes from the source API (Slack `users.list` with the bot token) is fetched the same way for the preview. If the server does not support range requests the preview fails with that reason; the archive is never downloaded during setup.
- **Volume figures**: for uploads the preview reads the stored archive and counts exactly. For links, the message count and file count are estimates from the listing (entry counts and sizes) plus a bounded sample of message entries, and the date range comes from entry names or the sample; the UI labels them as estimates. FR-016 already says "estimated message count"; treating the file count as an estimate for links follows from FR-008 — **Needs confirmation**.
- **Rationale**: A 100 GB archive cannot be fetched within two minutes; zip's central directory makes a listing-only preview possible.
- **Alternatives considered**: downloading the archive at setup (violates FR-008 and SC-005); accepting tar archives by link (no index; rejected for this version); exact counts by reading every message entry via range requests (unbounded time for large workspaces).

## R7. Binding the run to the approved preview (FR-009, FR-021, SC-008)

- **Decision**: The enforcement point is the run, not the fingerprint.
  - The run downloads a link archive **once** to local working space, computes its SHA-256, and performs conversion and plan computation only from that local copy. The upload case uses the stored upload the same way.
  - Before anything is written, the run computes the actual plan from the converted data and the organization's state at that moment and compares it with the approved plan using the rules in [data-model.md](./data-model.md) ("Plan comparison"). Any excess returns the import to awaiting approval with the new preview and notifies owners and the import manager.
  - Application is driven by the **approved** plan: only role elevations, matches, merges and private-channel access listed there are applied. The people, channel and subscription writes happen in one transaction that re-checks the affected rows under lock, so a change made to the organization between the comparison and the write is caught as drift and nothing is committed.
  - Approval requests carry the identifier of the preview the owner saw; an approval for a preview that has since been replaced is refused.
- **Archive identity for Update link**: an `archive_fingerprint` (SHA-256 over the zip central directory: entry names, sizes and checksums, plus total length). A new link with the same fingerprint keeps preview, approval and schedule. The fingerprint is a convenience check, not a security boundary: the per-entry checksums in a zip are not collision-resistant, so a deliberately crafted archive could match it. That is acceptable only because of the run-time comparison above.
- **Rationale**: The archive is fetched twice from storage Zulip does not control, by design (FR-008). Only a check against what was actually downloaded can hold.
- **Alternatives considered**: full-content hash at preview time (requires downloading the archive at setup); trusting the link host to serve the same bytes (no basis).
- **"Materially more new accounts"**: the run stops if new accounts exceed the approved number by more than `max(5, 1%)`, or if any new account above Member is not in the approved list. The tolerance exists because the Slack people list is read live at preview and again at run. **Needs confirmation** of the threshold.
- **Exclusions after approval**: excluding further channels keeps the approval (the run does less); re-including a channel returns the import to awaiting approval.

## R8. Running previews and runs (FR-022, FR-046, FR-048, edge case "two imports at once")

- **Decision**:
  - *Preview*: a `deferred_work` queue event `history_import_preview` carrying the import ID.
  - *Run*: a supervisor-managed management command, `process_history_imports`, modeled on `deliver_scheduled_messages`. Each minute it selects approved imports whose start time has passed, claims one with a row lock, and runs it, as long as fewer than `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` (default 2) are running server-wide. The import's row is the queue: "waiting" is an approved, due import that has not been claimed.
  - File downloads use `HISTORY_IMPORT_FILE_DOWNLOAD_PARALLELISM` (default 8) workers.
  - The run updates a heartbeat and phase counters on the row. An import found running with a stale heartbeat (process killed, server restarted) is marked failed with what had been written; it is not resumed.
  - At most one import per organization may be between submission and completion, enforced by a database constraint.
- **Rationale**: Runs last hours. RabbitMQ consumers that hold a message that long hit delivery timeouts and redelivery (the comments in `import_slack_data` show the workarounds that needs). A database-claimed job survives restarts predictably and gives scheduling for free.
- **Alternatives considered**: `deferred_work_high_latency` queue (redelivery semantics, no scheduling, no concurrency cap); cron (minute granularity is fine, but supervisor commands are how Zulip runs its other deliverers).

## R9. Permissions and non-disclosure (FR-002 to FR-005)

- **Decision**: New realm group setting `can_import_history_group` (default Administrators; "nobody" allowed; "everyone" and "everyone on the internet" not allowed; only owners may change it). One helper, `user_is_import_manager`, is used by every view and by the run. Every endpoint first checks feature availability and import-manager status and returns the same access-denied error whether or not the import ID exists. Approve and decline additionally require owner. Non-owner managers can modify only imports they created. Events about imports go only to owners and current import managers. The run re-checks at start that the creator is active and still an import manager (FR-005) and that the organization is active.
- **Rationale**: one decision point, checked at action time, including for actions reached from a notification link.
- **Alternatives considered**: administrator-only decorator (ignores the group setting); per-import secret links for approval (approval would then not be tied to an authenticated owner).

## R10. People (FR-023 to FR-028, edge cases)

- **Decision**:
  - *Matching*: case-insensitive on `UserProfile.delivery_email`, humans only. An export email that belongs to a bot or system account is a blocking conflict. Existing placeholder (mirror-dummy) accounts are treated as deactivated matches. People without an email are created as the converter would create them and counted separately; duplicate export emails collapse to one account.
  - *Matched accounts*: nothing is changed except, for active accounts, a role elevation listed in the approved plan, applied with `do_change_user_role`. Roles are compared by privilege, not by the numeric constant. Deactivated accounts get no role change and no subscriptions; no account is activated or deactivated.
  - *New accounts*: created with no usable password, the source name, time zone and avatar, the mapped role, the organization's default settings, active or deactivated according to the source. Creation reuses the existing user-creation internals and events but skips onboarding (welcome email, Welcome Bot messages, new-user announcement, default-channel subscriptions for guests). The exact factoring — a parameter on the existing function or a shared lower-level helper — is settled in implementation, without duplicating the creation logic.
  - *Role mapping*: the FR-025 table lives in one place, `zerver/lib/history_import/roles.py`, applied to the converter's output; where a converter does not expose a source role the table needs (for example Mattermost `team_admin`), the converter gains that field without changing what the new-organization flow does with it.
  - *Licenses and email restrictions*: the preview runs the same license check used when inviting users and blocks submission if it fails; new accounts whose address the organization's email restrictions would refuse are listed for the approver.
- **Rationale**: matches the spec's limits and reuses the paths that keep license counts, caches and events right.
- **Alternatives considered**: bulk-inserting `UserProfile` rows as `do_import_realm` does (skips events, licenses and system-group membership in a live organization).

## R11. Channels and subscriptions (FR-029 to FR-031, FR-038)

- **Decision**: A source channel merges into the existing channel with the same name ignoring case; an archived match is flagged and that channel is not imported. New channels are created with the source name, description and privacy through the existing creation helpers. Merged channels are not modified. Current source members with an active account after mapping are subscribed with `bulk_add_subscriptions`; nobody is unsubscribed. `UserMessage` rows for imported channel messages are created only for people who were members in the source and are subscribed afterwards, so in a channel with protected history the imported messages are visible to the people who were in the source channel, and in a channel with shared history Zulip's normal subscriber rule applies.
- **Rationale**: FR-038 asks for Zulip's normal rules given where content lands; this is what those rules give.
- **Alternatives considered**: giving every existing subscriber of a protected-history channel access to imported history (wider than the source membership); importing into a renamed channel on privacy mismatch (spec Assumption 7 rejects it).

## R12. No notifications, unreads or mentions (FR-035, FR-036, SC-007)

- **Decision**: Bulk loading bypasses the send path, so no events, emails or push notifications are produced. Every imported `UserMessage` row has the read flag set and has the mentioned, group-mentioned, wildcard-mentioned and alert-word flags cleared, so nothing appears in Mentions; the starred flag is kept where the converter sets it. No edit history is written. Content is rendered by the existing import rendering step. Messages carry no "imported" marker. New channels get `first_message_id` set; merged channels keep theirs.
- **Rationale**: the converters set the mentioned flag today, which is harmless in a brand-new organization but would populate Mentions in a live one.
- **Alternatives considered**: muting notifications around a normal send (still changes unreads).

## R13. Files (FR-039 to FR-044)

- **Decision**: The converters accept an optional file-fetch callable and an opt-in "also fetch files on other hosts" switch, both defaulting to today's behavior. History Import passes a callable backed by the outbound module (R3, R4). Each file is streamed to working space with a byte cap at the server's upload size limit, checked against the organization's remaining upload quota, retried on transient errors, and on success becomes an upload owned by the message's sender and linked from the message through the existing import-uploads step. On failure the message keeps the original link and the file is recorded with its name, channel or conversation, message time and one reason code from a fixed list (`not_permitted`, `unreachable`, `too_large`, `quota_exceeded`, `failed`). Reason codes are the only error detail shown to users. Custom emoji and avatars for new accounts are fetched through the same module.
- **Rationale**: one fetch path for everything attacker-influenced; failures cannot fail the run.
- **Alternatives considered**: a second pass that rewrites links after import (two writes per message); leaving non-source hosts as links (fails FR-040).

## R14. Archive safety (edge case "malformed or hostile archive")

- **Decision**: One archive module validates every archive before use: entry paths must stay inside the working directory (no absolute paths, `..` components or links), the total uncompressed size and the compression ratio are bounded (extending the checks in `do_convert_zipfile`), the layout must match the selected source, and free space in `IMPORT_TMPFILE_DIRECTORY` must cover the download plus extraction before either starts. A server setting, `HISTORY_IMPORT_MAX_ARCHIVE_LINK_SIZE_GB` (default: no limit other than free space), caps linked archives. Working directories are removed when the run ends, however it ends.
- **Rationale**: linked archives are not bounded by the upload limit, so disk exhaustion has to be prevented explicitly.

## R15. Failure, consistency and re-import (FR-047, FR-048, spec Assumption 12)

- **Decision**: The run has ordered phases: download archive, convert, download files, write. Nothing is written to the organization before the write phase. Within it, people, channels and subscriptions commit as one transaction; emoji, messages (per message file), reactions and attachments commit in batches. A failure records the phase reached and counts of what was committed; the organization is consistent after every batch. There is no retry and no undo. To limit accidental duplicates, the preview warns when the archive's hash or fingerprint equals that of a completed **or partially written failed** import in the organization.
- **Rationale**: one transaction for a million messages would hold locks for hours in a live organization.
- **Alternatives considered**: resumable runs with per-message source IDs (needs a mapping table of source message IDs; deferred, noted as a follow-up).

## R16. Audit log (FR-049, spec Assumption 6)

- **Decision**: New `AuditLogEventType` values for an import being created, submitted, approved, declined, started, completed, failed, cancelled and returned for re-approval, each with the import's ID and summary counts in `extra_data`, and the acting user (the approving or declining owner where applicable). Account creations, role changes and subscriptions made by a run are written by the existing action functions with `acting_user` set to the **approving owner** and a `history_import_id` key added to `extra_data`; the import's own rows give the import manager. The action functions gain an optional keyword for this in prep commits.
- **Rationale**: the approving owner is the person who authorized those changes and is the only participant guaranteed to hold the permission they require (for example, raising someone to Organization owner). A null acting user (the PRD's "system action") would make an elevation indistinguishable from other system activity.
- **Alternatives considered**: acting user = import manager (may be a non-owner who could not make these changes themselves); a separate per-import change table (duplicates the audit log).

## R17. Availability (FR-001)

- **Decision**: Server settings `HISTORY_IMPORT_ENABLED` (default `False`; Zulip Cloud's settings set it `True` at general availability) and `HISTORY_IMPORT_LIMIT_TO_SUBDOMAINS` (default `None` = all organizations; a list restricts the feature to those organizations, for the design-partner phase). A single helper, `history_import_enabled_for_realm`, feeds the views, the run, and a `realm_history_import_enabled` value in the client's initial state that hides the page and the permission setting. Turning the feature off while imports are pending leaves them unrunnable; the processor cancels them and notifies.
- **Rationale**: follows how other optional server features are switched; no schema change for a temporary rollout need.
- **Alternatives considered**: a per-organization database flag (needs a support-panel control and a migration for a phase that ends at general availability); reusing `MAX_WEB_DATA_IMPORT_SIZE_MB` (that setting also turns on import at organization creation, a different feature; it is reused only as the upload size limit, per FR-007).

## R18. User interface (FR-012 to FR-019, FR-045, FR-046)

- **Decision**: A new "Import history" section in organization settings (`web/src/settings_history_imports.ts`, templates under `web/templates/settings/`), structured like `settings_exports.ts`: a table of imports, a setup modal, and a detail view per import showing preview, exclusions, schedule, progress and summary, with Approve and Decline for owners. The detail view has a stable URL fragment (`#organization/import-history/<id>`), which is what Notification Bot messages link to; opening it only reads. Approve and decline are explicit button presses that send authenticated POST requests naming the preview being approved. Uploads go through tusd, as the existing import upload does, with a new authenticated hook branch. The "Who can import history" control is added to Organization permissions through the existing group-setting components. All strings are translatable; the UI is checked per `.claude/rules/ui-testing.md` and the visual-test skill during implementation.
- **Rationale**: FR-045 asks for the Export page's layout; a link into the web app satisfies "works from mobile by opening in the browser" and cannot approve anything by being opened.
- **Alternatives considered**: a server-rendered standalone approval page (second UI stack for one screen); an approve-by-link token (approval without authentication).

## R19. API and events

- **Decision**: REST endpoints under `/json/history_imports` and a `realm_history_import` event, documented in `zerver/openapi/zulip.yaml` with an API changelog entry and a feature-level bump, plus the new `can_import_history_group` realm setting in the existing realm settings endpoints and events. See [contracts/rest-api.md](./contracts/rest-api.md).
- **Rationale**: the web app needs them, and Zulip documents every endpoint.

## R20. Documentation (FR-052, SC-012)

- **Decision**: New help article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` (written per `docs/documentation/helpcenter.md`), sidebar entry, and edits to `import-from-slack.mdx`, `import-from-mattermost.mdx`, `import-from-microsoft-teams.mdx` and the shared include files so that they link to it instead of telling customers to ask support to delete their organization. Server settings and the internal-host allowlist are documented in `zproject/prod_settings_template.py` and the production docs, with a clear statement of what the allowlist exposes. The changelog gets an entry.

## R21. Measurement (FR-050, FR-051)

- **Decision**: The import row stores start and end times per phase, counts, and a failure reason code; weekly started/completed counts, duration and messages imported are queries over that table and the audit log. Operational logging goes to a dedicated `zulip.history_import` logger, with a filter-free rule enforced by construction: the code that logs never has the credentials or full URLs in hand (URLs are reduced to scheme and host before leaving the outbound module).
- **Alternatives considered**: new `analytics` count stats (not needed to answer the questions the spec lists).

## R22. Interaction with other subsystems

- **Organization export**: the new table is added to `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`; imports are server-side job records and their encrypted field must not travel in exports.
- **Organization deactivation and deletion**: pending imports are cancelled and their credentials cleared; rows cascade on deletion.
- **User deactivation / permission loss of the import manager**: handled at run start (FR-005) and by the processor's periodic pass for approved imports.
- **Stale drafts**: imports that have not been submitted within `HISTORY_IMPORT_DRAFT_EXPIRY_DAYS` (default 14) are cancelled so that stored credentials and uploaded archives do not linger — **Needs confirmation** (not in the spec; added so FR-010's intent holds for abandoned setups).
- **Rate limiting**: creating an import and updating a link are rate-limited per user with the existing rate limiter, since each triggers server-side fetches.

## Open items for confirmation

| # | Item | Where |
|---|------|-------|
| 1 | Imported messages appear after existing messages in conversations that already have messages | R2 |
| 2 | File count (and message count) are estimates for linked archives | R6 |
| 3 | Tolerance for "materially more new accounts": `max(5, 1%)` | R7 |
| 4 | Unsubmitted imports expire after 14 days | R22 |
| 5 | Archives are zip only for all three sources in this version | R6 |
| 6 | Changes made by a run are recorded with the approving owner as acting user | R16 |
| 7 | Release naming: checkout is 14.0-dev while the PRD names 13.0 / 13.1 | "What exists today" |
