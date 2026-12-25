# Research: History Import into an Existing Organization

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

This file resolves the open technical questions for the plan. Each entry gives the
decision, why it was chosen, and what was rejected. Where a decision depends on code
that has not yet been exercised, the entry says so and names the spike that settles it.

## Existing code this builds on

- `zerver/data_import/slack.py` (`do_convert_zipfile`), `zerver/data_import/mattermost.py`
  (`do_convert_data`) and `zerver/data_import/microsoft_teams.py` convert a source export
  into the Zulip export-style directory (`realm.json`, `messages-NNNNNN.json`, and so on).
- `zerver/lib/import_realm.py` (`do_import_realm`, `import_message_data`,
  `_import_message_file_worker`, `import_uploads`) imports that directory. It creates a new
  realm and asserts the target does not exist, so it cannot be used unchanged for an
  existing organization.
- `zerver/actions/data_import.py` (`import_slack_data`) runs the self-serve Slack import in
  the `deferred_work` queue worker (`zerver/worker/deferred_work.py`). It tracks progress in
  `PreregistrationRealm.data_import_metadata` and already handles redelivery and cleanup.
- `zerver/views/tusd.py` enforces the upload limit from `MAX_WEB_DATA_IMPORT_SIZE_MB`.
- `zerver/context_processors.py` `is_realm_import_enabled()` ties the existing new-organization
  import to `MAX_WEB_DATA_IMPORT_SIZE_MB != 0`. The default is `0`, so it is already off on
  self-hosted servers. It does not cover history import and must not be reused for it.
- `zerver/actions/message_send.py` `internal_send_private_message` sends from the Notification Bot.
- `zerver/models/realm_audit_logs.py` `AuditLogEventType` already has `REALM_IMPORTED = 229`.
- `zerver/models/realms.py` holds the per-realm group-setting pattern (`can_*_group`
  foreign keys to `UserGroup`).
- `zerver/lib/queue.py` provides the queue machinery. Email lookup uses
  `get_user_by_delivery_email` (imported in `zerver/actions/data_import.py`), which is the real
  address that FR-019 requires.
- `zerver/lib/streams.py` holds channel helpers (see R12).
- `puppet/zulip/manifests/app_frontend_base.pp` installs periodic jobs with the `zulip::cron`
  type, whose `manage` parameter runs a management command (see R4).
- `pyproject.toml` already depends on `cryptography` (see R9).
- `starlight_help/src/content/docs/import-from-slack.mdx`, `import-from-mattermost.mdx` and
  `import-from-microsoft-teams.mdx` are the help-center articles to update.

## R1. How imported data reaches an existing organization

**Decision**: Add a merge pipeline in a new module, `zerver/lib/history_import.py`. It reuses
the converters and the sequencing and bulk-write helpers from `import_realm.py`, but it maps
ids onto the existing realm, users and channels instead of creating a realm. `do_import_realm`
is not modified.

**Rationale**: The converters already produce a validated, sorted export-style directory. The
bulk message path already handles sender maps, `UserMessage` rows and attachments efficiently
enough for about one million messages (SC-003). Keeping `do_import_realm` unchanged protects the
new-organization import, which the spec says must not change.

**Alternatives considered**:
- Call `do_import_realm` after creating a temporary realm and then move data into the target.
  Rejected: moving data between realms touches every realm-scoped table and risks leaking data
  across organizations.
- Send each message through the normal send path. Rejected: it fires notifications, mentions,
  unread counts and edit history, all of which FR-032 forbids, and it is far too slow for
  one million messages.

**Spike required**: `import_realm.py` keeps module-level id maps (`ID_MAP`) and assumes it
owns the realm's id space. The spike must confirm that the bulk helpers can allocate ids
against a non-empty realm and that the `reset_import_state` pattern is safe for a long-lived
worker. This is the largest technical risk in the plan (see plan.md, Complexity Tracking).

## R2. Archive links without storing a full copy

**Decision**: Read archive links through a seekable, HTTP-Range-backed file object. The zip
central directory is read first to build the preview, then members are streamed. The archive is
never written to disk or to upload storage during setup or while waiting. The converters are
changed to accept a file-like object instead of a path. That change is a separate preparatory
commit with no behavior change.

**Rationale**: FR-005 forbids a stored copy during setup and waiting. Range requests read only
the central directory and the message members the preview needs. A 100 GB archive needs no
local disk.

**Alternatives considered**:
- Download to a temporary file during preview and delete it afterwards. Rejected: a full copy
  exists during setup, which FR-005 forbids.
- Require uploads only. Rejected: FR-004 and User Story 6 require archive links.

**Fallback**: If the server does not answer Range requests (`Accept-Ranges: bytes` and a
correct `Content-Range`), the link is refused at setup with a message asking for a server that
supports ranges. The import manager can then upload a file within the limit. A silent full
download is not allowed.

**Spike required**: Confirm that `zipfile` works over the Range-backed object for both Slack and
Mattermost layouts, and measure preview time on a multi-gigabyte sample.

## R3. Preview build

**Decision**: The preview runs as a background job. It converts only enough of the archive to
compute the summary: channel matches, person matches, message and file counts and the date range.
Only the small summary and the person and channel mapping rows are stored, never converted
message bodies.

**Rationale**: FR-008 requires a preview within about two minutes without holding the archive.
Storing mapping rows (not message bodies) keeps the database small and gives the owners'
approval a stable description of what will run (FR-016, FR-018).

**Alternatives considered**: Compute the preview synchronously in the web request. Rejected: it
exceeds a request timeout for large archives.

## R4. Scheduling, approval and the two-run concurrency cap

**Decision**:
- Approval (or an owner's own submission) enqueues a `history_import` event on the
  `deferred_work` queue, which is how Slack imports already run.
- A new management command, run every minute through a `zulip::cron` entry with its `manage`
  parameter, enqueues approved imports whose `scheduled_start` has passed.
- The start of each run takes a PostgreSQL advisory lock, counts runs in `running` state, and
  leaves the import `queued` if two are already running (FR-046). The lock keeps two workers
  from both seeing one free slot. No existing advisory-lock usage was found in `zerver` or
  `zproject`, so this is a new pattern and the implementation must keep it small and tested.

**Rationale**: The queue handles immediate work, cron handles time-based work without anyone
logged in, and the advisory lock makes the cap correct across workers.

**Alternatives considered**:
- Scheduled runs via a long-sleeping worker. Rejected: one stuck process would hold a slot.
- Counting running rows without a lock. Rejected: two workers can both read a count of one.

**Verify at implementation time**: that an advisory-lock helper exists in the codebase or can be
added in the same style, and the exact cron file location.

## R5. Resume after failure, without duplicate messages

**Decision**: Each batch of messages is committed in one database transaction together with its
checkpoint (the last committed source position). A restart resumes from the checkpoint. File
downloads are recorded per (import, source URL), so a restarted run does not download or upload
a file twice.

**Rationale**: If the checkpoint and the batch commit together, a restart cannot re-insert a
committed batch and cannot skip an uncommitted one. This satisfies FR-044 without a per-message
mapping table, which would add about one million rows per import.

**Alternatives considered**:
- Store a row per source message to deduplicate on restart. Rejected: large table growth for a
  guarantee the batch transaction already gives.
- Restart from the beginning and skip existing messages. Rejected: it cannot tell imported
  messages from genuine ones and is slow.

**Caveat**: Uploaded file objects live in object storage, which is outside the transaction.
The per-URL download record plus cleanup of unreferenced uploads on failure covers this.

## R6. Suppressing notifications, mentions, unread state and edit history

**Decision**: Imported messages are written by the bulk path, not by the send path.
`UserMessage` rows for imported messages are written with the read flag set and without mention
or wildcard-mention flags. No push, email or outgoing-webhook event is enqueued. No
`MessageEditHistory` is written.

**Rationale**: This makes FR-032 a property of the write path rather than something each
notification site has to check, which is how Zulip's existing import already avoids
notifications.

**Verify**: A test asserts that a completed run enqueues no notification, email or push events,
creates no `MessageEditHistory`, and leaves no unread `UserMessage` rows for imported messages
(SC-005).

## R7. Who may import: the "Who can import history" group

**Decision**: Add a realm group setting `can_import_history_group` with a foreign key to
`UserGroup`, defaulting to the Administrators system group. Only organization owners may change
it, enforced in the settings action. Owners are always allowed to import, regardless of group
membership (per the spec's Assumptions).

**Rationale**: It follows the existing `can_*_group` pattern exactly, so the settings UI, API
and permission checks are familiar to maintainers.

**Consequence**: This needs a schema migration and an API changelog entry, because the realm
setting is exposed through the API. See `contracts/`.

## R8. Enablement and per-organization rollout

**Decision**:
- A new server setting, `HISTORY_IMPORT_ENABLED`, defaults to `False`. Zulip Cloud's
  configuration sets it to `True`.
- The design-partner rollout (from 2027-02-01) uses a list setting,
  `HISTORY_IMPORT_ALLOWED_REALM_STRING_IDS`, that is empty by default. A realm must be on the
  list, in addition to the enabled setting, for the feature to appear. This avoids a second
  migration for a temporary rollout gate.

**Rationale**: Zulip has no general per-organization feature-flag mechanism (the search of
`zerver` and `zproject` found only webhook fixtures). A list setting provides per-organization
control with no schema change, and it can be removed when the rollout ends.

**Alternatives considered**: A `Realm.history_import_enabled` boolean. It works and is
cleaner in the long run, but it adds a migration for a temporary rollout. This is an open
question for the maintainers (see plan.md, Open Items).

## R9. Storing source credentials

**Decision**: Source credentials are encrypted at rest with a symmetric key derived from a
server secret, held only in the import row, and deleted on completion, failure or cancellation
(FR-007).

**Rationale**: The codebase has no general credential-encryption helper. `cryptography` is
already a dependency in `pyproject.toml`, so Fernet can be used without adding a package. A
single helper in `zerver/lib/history_import.py` keeps the scope narrow.

**Alternatives considered**:
- Store credentials in plain text in the database. Rejected: FR-007 requires encryption.
- Store them in the queue event payload. Rejected: queue contents are logged and persisted in
  some deployments.

**Security review required**: This is a security-sensitive area (AGENTS.md "When to Pause and
Discuss"). See plan.md, Constitution Check.

## R10. Downloading files from any host referenced by the export

**Decision**: Files are downloaded only from URLs that appear in the export, from any host the
export references, including private hosts (FR-038). Requests use timeouts, a size limit,
bounded retries (FR-039), and the source credentials only for the matching source host. Each
URL is downloaded once per import (R5).

**Rationale**: FR-038 is an explicit requirement. The narrow scope (URLs present in the export,
no arbitrary redirects followed to other hosts) limits the server-side request forgery exposure
that the requirement creates.

**Security review required**: This allows server-side requests to private networks by design.
It needs review before launch, as the spec's Assumptions already note. See plan.md, Open Items.

## R11. Matching people

**Decision**: Match source people to accounts by `delivery_email`, compared case-insensitively.
Ambiguous matches (two accounts, or two source accounts sharing one address) are reported in the
preview and never auto-resolved (spec edge case). A source person without an email gets a
placeholder attribution and is listed in the summary (spec edge case).

**Rationale**: `delivery_email` is the real address on the account, as FR-019 and the spec's
Assumptions require. `get_user_by_delivery_email` already exists and is used by the Slack import.

**Verify**: The case-insensitive lookup on `delivery_email` returns the same account as an
exact-match lookup for the common case, with an index usable for the query on large
organizations.

## R12. Matching channels

**Decision**: Match a source channel to an existing channel by name, compared case-insensitively.
A merged channel keeps its existing settings. The preview shows the target's privacy (FR-026 and
the spec's privacy edge case).

**Verify**: Zulip's channel-name uniqueness rule is case-insensitive. The existing name-lookup
helpers in `zerver/lib/streams.py` are reused rather than reimplemented. The exact helper is
confirmed at implementation time.

## R13. Audit and failure notifications

**Decision**: New `AuditLogEventType` values record each lifecycle event (FR-047), using the next
free ids in the realm group. The number is checked against the enum at implementation time, not
assumed. Failure notifications (FR-042) are Notification Bot direct messages, the same mechanism
as completion notifications.

## R14. Interface and documentation

**Decision**: The web UI is a new page in the organization settings, reached from the
settings sidebar and visible only to permitted users. The internal JSON endpoints are not part of
the public REST API, so they are not added to `zerver/openapi/zulip.yaml`. The new realm setting
is exposed in the API, so `zulip.yaml` and the double-entry changelog are updated.
Help-center articles are updated for each source.

**Rationale**: AGENTS.md requires API docs for backend API changes, and help-center updates for
user-facing changes. Keeping the import endpoints internal avoids committing to a public API for
a feature whose details are still changing.

## Summary of unresolved items

| Item | Status |
|------|--------|
| R1 bulk writes against a non-empty realm | Spike required |
| R2 converters reading through Range-backed file objects | Spike required |
| R4 advisory lock (no existing usage) | Spike or implementation-time check |
| R8 per-organization rollout mechanism | Open question (plan.md) |
| R10 private-host downloads | Security review required |
| R12 case-insensitive channel uniqueness rule | Verify at implementation |

## Verification results (Phase 1 lookups)

### R4 advisory locks and cron (T003)

- `git grep -n advisory zerver zproject` finds no PostgreSQL advisory-lock usage outside webhook
  fixtures. The lock is a new pattern. The planned implementation calls a PostgreSQL advisory lock
  function through `connection.cursor()` with a constant key and no string formatting (not yet written).
- Cron: `zulip::cron` is defined in `puppet/zulip/manifests/cron.pp`. Its `manage` parameter runs
  `./manage.py <manage>` from `/home/zulip/deployments/current/`. Example: `app_frontend_once.pp`
  uses `manage => 'enqueue_digest_emails'`. `app_frontend_base.pp` holds only one `zulip::cron`
  (`fetch-tor-exit-nodes`). The plan puts the per-minute entry there; because that file runs on every
  frontend host, `process_history_imports` must claim each import with an atomic conditional update so
  two hosts cannot both enqueue it.

### R12 channel-name matching (T004)

- `zerver/lib/streams.py` `check_stream_name_available` and `zerver/models/streams.py`
  `get_realm_stream` both match with `name__iexact`. The helper to reuse is `get_realm_stream`
  (`zerver/models/streams.py`), and `check_stream_name_available` for create paths.
- Uniqueness is case-insensitive at the application level. The database has only a non-unique
  `upper_stream_name_idx` index on `Upper("name")`, so the rule is enforced in code, not by a constraint.

### R11 people matching (T005)

- `zerver/models/users.py` declares the constraint `zerver_userprofile_realm_id_delivery_email_uniq`
  on `(realm, Upper(delivery_email))`, which is a unique index. Lookups by `delivery_email__iexact`
  (`get_user_by_delivery_email`, used by `zerver/actions/data_import.py`) therefore use an index.
- Because the index is unique per realm, two accounts cannot share a delivery email in one realm. The
  `conflict` status for two accounts is therefore not reachable through this constraint; it can still
  arise when two source people share one address.

### R13 audit-log event ids (T006)

- In `zerver/models/realm_audit_logs.py`, the realm group is 201 to 230 (`REALM_IMPORTED = 229`,
  `REALM_EXPORT_DELETED = 230`). Ids 231 to 299 are unused.
- Next free ids for the eight history import events: 231 to 238, in the order created, submitted,
  approved, declined, started, completed, failed, cancelled.
