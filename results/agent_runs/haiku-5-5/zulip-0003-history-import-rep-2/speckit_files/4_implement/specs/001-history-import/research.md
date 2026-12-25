# Research: History Import into an Existing Organization

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves the open technical questions for the plan. Nobody was
available to answer, so each decision below was made from the repository as it
stands. Each one lists the alternatives and the reason. Decisions marked
**OPEN** need a human owner to confirm before the dependent tasks start.

## Findings from the codebase

- **Existing importers create a new realm only.** `zerver/lib/import_realm.py::do_import_realm`
  creates the realm, then bulk-loads users, streams, recipients, subscriptions,
  and messages with new ids (`allocate_ids`, `re_map_foreign_keys`). It begins with
  `reset_import_state()` and runs `create_internal_realm()` when needed. It is
  driven by `zerver/actions/data_import.py::import_slack_data` (self-serve
  flow, `PreregistrationRealm`, `is_import_work_queued`) and by the management
  command path.
- **Converters produce a dump directory.** `zerver/data_import/slack.py::do_convert_zipfile`,
  `mattermost.py::do_convert_data`, `microsoft_teams.py`, and
  `rocketchat.py::do_convert_data` write the Zulip intermediate format
  (`realm.json`, `messages-*.json`, `uploads/`, `avatars/`, `emoji/`,
  `migration_status.json`). `zerver/data_import/import_util.py` has the shared
  builders (`build_user_message`, `build_message`, `make_user_messages`,
  `build_usermessages`).
- **User message flags.** `build_user_message` sets `flags_mask = 1` (read),
  adds `8` for mentioned, `16` for wildcard mention, `2048` for private. For
  imported messages the merge importer sets read and never mentioned, so they
  produce no unread count or Mentions entry (FR-032, SC-006).
- **Outgoing HTTP.** All outgoing requests go through `zerver/lib/outgoing_http.py::OutgoingSession`
  with a `role`, a timeout, and retries. It sends traffic through the Smokescreen
  proxy (`[http_proxy]` in `zulip.conf`). Smokescreen denies non-public IPs by
  default. Operators can allow specific hosts (`docs/production/deployment.md`,
  "Customizing the outgoing HTTP proxy").
- **Existing Slack file fetch** (`zerver/data_import/slack.py`, around
  `requests.get` calls in `fetch_team_icons` and `check_slack_token_access`)
  uses `requests` directly, bypassing `OutgoingSession`. The Teams converter
  (`microsoft_teams.py`, `requests.get` near line 240) does the same. This is
  relevant to FR-037/FR-038: file fetches in the new feature must go through
  `OutgoingSession`.
- **Upload.** `zerver/lib/upload/__init__.py::upload_message_attachment(..., target_realm=...)`
  already takes a target realm and returns `(path_id, url)`. Files can be
  owned by an arbitrary sender, which matches FR-036.
- **Queues.** `zerver/worker/deferred_work.py` (`DeferredWorker`, queue
  `deferred_work`, `MAX_CONSUME_SECONDS = None`) handles long jobs. Its
  docstring says a dedicated queue can be configured per event type
  (`dedicated_*_queue`). Retries use `retry_event`.
- **Audit log.** `zerver/models/realm_audit_logs.py::RealmAuditLog` has integer
  event types. The last realm-level value seen is `REALM_DOMAIN_CHANGED = 219`.
  New values follow it.
- **Notification Bot.** `zerver/actions/message_send.py::internal_send_private_message`
  sends a DM from a system bot (`get_system_bot` in `zerver/models/users.py`).
- **Group settings.** Realm permissions are `UserGroup` foreign keys on
  `zerver/models/realms.py::Realm` (for example `can_create_bots_group`). A new
  "Who can import history" setting follows that pattern.
- **Feature gating.** `zerver/context_processors.py::is_realm_import_enabled`
  depends on the server setting `MAX_WEB_DATA_IMPORT_SIZE_MB`
  (`zproject/default_settings.py`). The existing `MAX_FILE_UPLOAD_SIZE = 100`
  (MB) is the upload limit in FR-047.
- **Help center.** The four existing import articles are
  `starlight_help/src/content/docs/import-from-{slack,mattermost,microsoft-teams,rocketchat}.mdx`.

## Decisions

### R-1: Merge importer is a new package, not an extension of `do_import_realm`

- **Decision**: Create `zerver/lib/history_import/`. It reuses the converters,
  `import_util` builders, and upload helpers. Shared low-level helpers move
  out of `import_realm.py` in a no-behavior-change prep commit.
- **Rationale**: `do_import_realm` allocates ids for everything in a fresh
  realm and assumes it owns the realm. Merging needs existing user and stream
  ids resolved by email and name, and needs writes that carry no side effects.
  Keeping the new-organization path separate protects FR-048.
- **Alternatives considered**:
  - Add a "merge into realm X" mode to `do_import_realm`. Rejected: mixes two
    lifecycles in one large function and raises risk to the existing flow.
  - Run `do_import_realm` into a temporary realm and move rows over. Rejected:
    twice the storage and the moved rows still need id remapping, with no
    benefit.

### R-2: Two-phase job on a dedicated deferred queue with a DB-backed state machine

- **Decision**: `HistoryImport` rows hold the state (setup, previewing, awaiting
  approval, approved, running, completed, failed, cancelled, declined). The
  preview and run each run as an event on a dedicated queue handled by a worker
  in `zerver/worker/history_import.py`. Each step commits its state change in a
  transaction, so a redelivered event is idempotent.
- **Rationale**: Matches the existing `import_slack_data` pattern
  (redelivery-safe, `created_realm`-style markers) and the long-job design
  documented for `deferred_work`.
- **Alternatives considered**: Run in the request thread (rejected, minutes-long
  work). Use a cron polling loop (rejected, adds latency and delays FR-013 for
  scheduled starts). The scheduled start is a worker-side delay via a
  scheduled event, not a poll.

### R-3: File downloads, private networks, and the FR-037 gate

- **Decision**: All history-import file downloads go through `OutgoingSession`
  with a dedicated role (for example `history_import`). Zulip's code never
  bypasses Smokescreen. Public hosts work by default. Hosts on a source's
  private network work only when the server operator adds them to the
  Smokescreen allow list (`[http_proxy] allow_addresses`). Zulip Cloud's
  allow-list policy is **OPEN** and needs security-owner review.
- **Rationale**: The spec states that FR-037's private-network requirement
  bypasses protections against outgoing requests to internal addresses, and
  that it must be reviewed by security owners before planning is final. The
  Zulip docs already describe Smokescreen allow-lists as the intended way to
  permit internal hosts. Moving the decision into operator config keeps the
  application code free of an SSRF bypass.
- **Alternatives considered**:
  - Disable the proxy for history-import requests in code. Rejected: removes
    SSRF protection for an authenticated but untrusted-input path (archive
    content chooses the URL).
  - Allow the import manager to type any host. Rejected: same risk; and the
    URL comes from the export.
- **Status**: The public-host part (tasks in commit 4) can proceed. The
  private-network part is **blocked on security review**.

### R-4: Preview and run read archive links, never store them

- **Decision**: The preview and each run fetch the archive from the link
  (FR-004). Only the URL and optional credentials are stored on the import.
  If a fetch fails with an expired or invalid link, the run goes to `failed`
  with a reason of "archive link expired" and can be retried after the link is
  replaced (FR-005, Assumptions).
- **Rationale**: Matches the spec and avoids copying untrusted archives into
  Zulip's storage before approval.
- **Alternatives considered**: Copy the archive at setup (rejected by FR-004).

### R-5: Idempotency and resume through mapping tables

- **Decision**: Keep an `imported message` mapping from the source message key
  (source type, source channel or conversation id, source timestamp, author,
  and the source's own message id where present) to the Zulip message id, with
  a unique constraint on the realm and source key. Batches commit together with
  a checkpoint row. On resume, batches already recorded are skipped. A re-run of
  a completed archive hits the same mapping and skips duplicates (FR-049,
  Assumptions).
- **Rationale**: Content hashes are unreliable across converters. Mapping
  rows give an explicit, testable guarantee.
- **Alternatives considered**: Match on timestamp and content (rejected,
  collisions drop real messages).
- **Source key per format (resolved in the tasks phase, T004)**: The converters
  write the Zulip intermediate dump, and that dump does not carry the source's
  own message id. Slack keeps `ts` only as a float that the converter turns into
  whole seconds (`date_sent`), and Mattermost keeps `create_at` in seconds.
  Teams keeps no Graph message id on the dumped message. So the key is built
  from fields that the dump does carry, and the converters stay unchanged:
  `{source}:{conversation_key}:{date_sent}:{sender_key}:{ordinal}`, where
  `conversation_key` is the stream or direct-message-group key in the dump,
  `sender_key` is the dump's sender id, and `ordinal` counts earlier messages in
  the same dump with the same first four parts. Converter output order is
  deterministic for the same archive, so a re-run of the same archive yields the
  same keys. The consequence, recorded as D14 in tasks.md, is that two different
  archives with identical timestamps and senders can collide on the same keys.

### R-6: No notifications, Mentions, unread, or edit history

- **Decision**: Write messages directly in bulk, as `import_realm.py` does,
  and not through `do_send_messages`. Set `UserMessage` flags to read and never
  mentioned. Do not create `MessageEditHistory` rows. Do not enqueue
  notification events (`missedmessage` and push). Add a test that checks no
  emails, push jobs, unread counts, or Mentions rows for imported messages.
- **Rationale**: `do_send_messages` is built for live traffic. It would
  trigger notifications and unread counts.
- **Alternatives considered**: Send through `do_send_messages` with a
  suppression flag (rejected: adds a flag to the hot path that every live
  message goes through).

### R-7: Concurrency limit of two per server

- **Decision**: The run claim is a single transaction that counts running
  imports and sets the state to running only if fewer than two are running
  (FR-050). Otherwise the event is re-enqueued with a delay.
- **Rationale**: Simple, testable, and works across worker processes.
- **Alternatives considered**: A single-consumer queue (rejected: a second
  queue consumer on another host would not be limited).

### R-8: Credentials are deleted when the run ends

- **Decision**: Source credentials (Slack bot token, Microsoft Graph
  credentials) are stored on the import and cleared on completion, failure, or
  cancellation (FR-044).
- **Open detail**: Confirm whether the repo already has an encrypted-field
  helper for secrets at rest. Not verified in this planning pass. If none
  exists, the tasks phase must decide between a new helper and a short-lived
  store. This is security-sensitive, so it is part of the R-3 review.

### R-9: Per-organization enablement and the group setting

- **Decision**: Add a `Realm` boolean `history_import_enabled` (default false),
  set by a management command for design partners (FR-046). Add a group
  setting `can_import_history_group`, default to administrators, which plus
  owners controls access (FR-006). Both need migrations (see data-model.md).
- **Rationale**: Realm booleans and group settings are the established
  patterns for per-org feature switches and permissions.
- **Alternatives considered**: Server-wide setting only (rejected: FR-046 asks
  for per-organization enablement).

### R-10: Internal endpoints, not public API

- **Decision**: The Import history page uses internal `/json/` endpoints, like
  other settings pages. They are not documented in `zerver/openapi/zulip.yaml`.
- **Rationale**: The spec's scope is the web app. A public API can be added
  later with its own compatibility review (`docs/processes/api-design.md`).

## Unresolved items (need an owner)

1. **FR-037 private-network fetch policy** (R-3): security review required before the private-network tasks start.
2. **Migrations** (data-model.md): schema review required per AGENTS.md; must be backward compatible with the previous release (`docs/subsystems/schema-migrations.md`).
3. **Secrets at rest** (R-8): confirm the helper approach.
4. **Source key per format** (R-5): confirm against each converter during tasks.
