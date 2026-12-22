# Phase 0 Research: History Import into an Existing Organization

**Feature**: `001-history-import` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every unknown in the plan's Technical Context. Each
entry records the decision, why it was chosen, and what else was considered.
Nobody was available to answer questions, so every decision below was made
by the planner from the spec, the PRD decisions recorded in the spec, and
the existing code. Entries marked **⚠ Confirm** change or narrow a spec
requirement, or need a stakeholder to sign off before implementation.

Code references are to symbols, not line numbers, per `AGENTS.md`.

---

## R1. Message ordering of imported messages among existing messages ⚠ Confirm

**Question**: FR-027 says each imported message "MUST sort by sent time
among existing messages in the same conversation". How can Zulip do that?

**Findings**:

- Zulip orders messages by `Message.id` everywhere: `zerver/lib/narrow.py`
  fetches with `order_by("id")`, anchors, unread tracking, `first_unread`,
  the web app's message lists, and the mobile apps all assume that a larger
  ID means a later message.
- `Message.id` comes from one server-wide sequence shared by every
  organization on the server (`AbstractMessage.id`, an `AutoField`).
  An existing organization's messages already use IDs up to "now", and
  other organizations keep using the sequence. There is no free range of
  low IDs to put history into.
- Giving existing messages new IDs isn't possible. Message IDs are in
  links, client caches, push notifications, `UserMessage`, `Reaction`,
  `SubMessage`, `ScheduledMessage`, `Attachment.messages`, edit history,
  analytics and exports.
- The new-organization importer (`zerver/lib/import_realm.py`,
  `get_incoming_message_ids(sort_by_date=...)`) only sorts imported
  messages among themselves. That's enough there because the organization
  has no earlier messages.
- Zulip already shows messages whose IDs and timestamps disagree: messages
  moved into a topic keep their IDs, so the topic is in ID order and the
  date dividers handle it.

**Decision**:

1. The run allocates new message IDs in batches, and within each batch the
   messages are sorted by `(date_sent, source order)`. The whole import is
   also processed in sent-time order. So imported messages are always in
   sent-time order relative to each other, in every conversation.
2. `Message.date_sent` is the source timestamp (FR-027's "keeps its
   original timestamp as its sent time" is met as written).
3. In the cases where imported and pre-existing messages share a
   conversation, imported messages are shown **after** the pre-existing
   ones, because their IDs are larger. That covers DM conversations that
   already exist (FR-026), and a thread whose computed topic name happens
   to match an existing topic in a merged channel. Each message still
   shows its original date.
4. Most imported content doesn't share a conversation with existing
   messages. Non-thread channel messages go to the new topic `imported
   from <source>`, and thread topics are named by the converters'
   date-and-text rule, so they rarely match existing topics.

**This narrows FR-027 and acceptance scenario 1.2** ("sorts before any
Zulip message sent after that time in the same channel and topic") for
conversations that already have messages. The preview reports how many
existing DM conversations and topics will get imported history after their
existing messages, so owners see it before approving. A stakeholder needs
to confirm this. The other option would be a cross-cutting change to how
every Zulip client orders messages, which would need its own design.

**Alternatives considered**:

- *Order by `date_sent` in narrows*: changes the fetch API, the unread and
  anchor semantics, and every client. Out of scope for this feature.
- *Negative or reserved ID ranges*: `-1` and other negative values are
  sentinels in several APIs, local echo uses fractional IDs, and a reserved
  range can't be created retroactively on a server already in use.
- *Put imported DMs into a separate conversation*: contradicts FR-026.

---

## R2. How conversion and writing are split

**Question**: Can the existing converters and `do_import_realm` be reused
to write into an organization that already exists?

**Findings**:

- The converters (`zerver/data_import/slack.py:do_convert_zipfile` and
  `do_convert_directory`, `mattermost.py:do_convert_data`,
  `microsoft_teams.py:do_convert_directory`) produce a directory in Zulip's
  export format: `realm.json`, `messages-*.json`, `uploads/`, `emoji/`,
  `avatars/` and `attachment.json`. Every ID in it is local to that
  directory.
- `zerver/lib/import_realm.py:do_import_realm` always creates a **new**
  `Realm`. It assumes it owns every row (system groups, `Recipient`s,
  `Subscription`s, and so on), and it writes everything in one go, with no
  checkpoints.

**Decision**: Keep the converters as the only place that understands each
source's format (spec assumption: thread-to-topic rules, emoji, reactions,
pins and name normalization come from them). Add a new **merge writer**,
`zerver/lib/history_import/merge.py`, that reads the converter's output
directory and writes it into the existing realm:

- It maps converter user IDs to existing or new `UserProfile`s (R10),
  converter streams to existing or new `Stream`s (R11), and converter
  direct message groups to existing or new `DirectMessageGroup`s. It
  reuses `zerver/models/recipients.py:get_or_create_direct_message_group`
  for every DM, including one-to-one DMs (since migration 0798, personal
  conversations are direct message groups too).
- It reuses the small pure helpers in `import_realm.py`. These include
  `fix_upload_links`, `fix_message_content_attributes`, the rendering in
  `import_message_data`/`_process_message_file`, and
  `re_map_realm_emoji_codes`. When a helper is coupled to the module-level
  `ID_MAP`, a preparatory commit factors it so that it takes the ID maps
  as arguments.
- It writes in batches (R8), so a run can resume and memory use is
  bounded.

**Alternatives considered**: Running `do_import_realm` into a temporary
realm and then moving the rows across. That doubles the I/O, and moving
messages between realms touches `realm_id` on `Message`, `UserMessage`,
`Attachment` and `Reaction`, which is error-prone. Writing a new importer
per source would duplicate thousands of lines of converter logic.

---

## R3. Reading an archive link without storing a copy (FR-005, FR-006, SC-005)

**Findings**: Slack, Mattermost (`mmctl export create` produces a zip with
`import.jsonl` and `data/`), and the Microsoft Teams export are all
distributed as zip archives. A zip's table of contents (the central
directory) is at the end of the file, so a reader that can seek can list
the entries and read individual entries without downloading the rest.
`zipfile.ZipFile` accepts any seekable binary file object. No range-request
zip library is in `uv.lock`, and none is needed.

**Decision**:

- Add `zerver/lib/history_import/remote_archive.py` with
  `RangeRequestFile(io.RawIOBase)`. It's a read-only, seekable file object
  that serves `read()` with HTTP `Range:` requests through the import
  session (R5), with a small block cache.
- Setup issues `HEAD`, then `GET bytes=0-0`. It requires a
  `206 Partial Content` response, a `Content-Range` total length, and an
  https URL after redirects. Otherwise the link is rejected with a clear
  error: unreachable, no range support, or redirects to non-https.
- The preview opens `zipfile.ZipFile(RangeRequestFile(...))` and reads
  only the central directory and the metadata entries each source needs:
  - Slack: `users.json`, `channels.json`, `groups.json`, `dms.json`,
    `mpims.json`, plus the sizes of the per-day files, which give an
    estimated message count. The estimate is the per-channel sum of
    per-day file sizes, calibrated by reading a bounded sample of day files.
  - Mattermost: `import.jsonl`, streamed line by line. Only the `user`,
    `team`, `channel` and `direct_channel` records are parsed. Post lines
    are counted, and their `create_at` values give the date range. File
    attachments under `data/` aren't read.
  - Teams: `users/usersList.json` and the `teams/` channel metadata files.
- Uploaded archives use the same code, reading the local file (or the S3
  object through range GETs on the upload backend). This keeps one code
  path.
- The archive is downloaded in full only when the run starts, into
  `settings.IMPORT_TMPFILE_DIRECTORY` (or the system temp directory). It's
  deleted when the run ends.

**Alternatives considered**: Downloading the whole archive at setup
(violates FR-006 and SC-005); third-party `remotezip` (adds a dependency
for about 100 lines, and wouldn't route through `OutgoingSession` without
patching).

---

## R4. Archive fingerprint (FR-011, FR-016, FR-018)

**Decision**: The fingerprint is a SHA-256 hash of a canonical
serialization of the zip's central directory. That is, for each entry,
sorted by name: name, CRC-32, compressed size and uncompressed size, plus
the archive's total length. The fingerprint is stored as hex in
`HistoryImport.archive_fingerprint`.

- **Update link**: the new link's central directory is read and
  fingerprinted. If it's equal, the preview, approval and schedule are
  kept. If it isn't, the import goes back to `previewing` (FR-016).
- **Run start**: after the full download, the fingerprint is recomputed
  from the local file. If it differs, the run fails before anything is
  written (US7 scenario 3). Extraction with `zipfile` also checks every
  entry's CRC-32, so content swapped under an unchanged directory is
  detected too.

**Rationale**: Pre-signed links to the same object have different URLs,
and often no stable `ETag` across storage providers. The central directory
identifies the content and is cheap to read remotely.

**Alternatives considered**: `ETag`/`Last-Modified` (not stable across
re-signed URLs or mirrors, and the server controls them); a hash of the
full archive (needs a full download at preview time, violates FR-006).

---

## R5. Outbound requests: SSRF protection and where credentials go (FR-032, SC-008) ⚠ Confirm (operator requirement)

**Findings**:

- `zerver/lib/outgoing_http.py:OutgoingSession` sends requests through the
  Smokescreen proxy (`[http_proxy] host`/`port`). Smokescreen blocks
  private, loopback, link-local and metadata addresses unless
  `[http_proxy] allow_addresses`/`allow_ranges` permit them
  (`docs/production/deployment.md`, `system-configuration.md`).
  - In **development**, no proxy is set.
  - If an operator sets `[http_proxy] host =` to empty, there is **no**
    protection.
- `zerver/data_import/import_util.py:_data_import_session` already
  downloads files through `OutgoingSession(role="data_import")`.
- Some source API calls bypass the proxy. `slack.py:get_slack_api_data`
  and `check_token_access` and `microsoft_teams.py` API pagination call
  `requests.get(...)` directly with the bearer token.
- For Microsoft Teams, `UploadFileRequest.headers` attaches the Graph token
  to `hosted_content_api_url`. Slack `url_private` downloads don't set
  headers.

**Decision**:

1. Add `zerver/lib/history_import/outgoing.py` with
   `HistoryImportSession`, a subclass of `OutgoingSession` with
   `role="history_import"` and the existing data-import `Retry` policy.
   - It turns off automatic redirects. It follows at most 5 redirects
     itself, re-checking each hop: https is required for archive links,
     and the credential policy (point 3) is applied again.
   - Smokescreen checks every hop, because every request goes through it.
2. Every outbound request made by an import goes through this session.
   That covers the archive link, file downloads, avatars, emoji, and the
   Slack and Graph API calls. A preparatory refactor makes the converters
   take a `requests.Session` (default `_data_import_session`) instead of
   calling `requests.get` directly. That also fixes the existing
   proxy-bypassing calls for the command-line converters.
3. A credential policy, `credentials_for_url(source, url)`, attaches
   credentials only when the URL is https and its host is exactly one of
   the vendor's hosts:
   - Slack: `slack.com`, `files.slack.com`, and `*.slack.com` hosts that
     Slack Enterprise Grid uses for the API;
   - Microsoft: `graph.microsoft.com`;
   - Mattermost: none.

   The converters stop putting `Authorization` headers into
   `UploadFileRequest`. Headers are added at request time by the policy,
   so a file URL on a customer domain never gets a token.
4. **Production needs the proxy.** When `settings.PRODUCTION` is true and
   the outgoing proxy isn't configured, history import refuses to make
   outbound requests. A Django system check (`zerver/checks.py`) reports
   an error if `HISTORY_IMPORT_ENABLED` is on without a proxy. This puts
   in code the spec's statement that the outgoing-request protections
   always apply. Operators who turned off Smokescreen must turn it back on
   to use this feature. This needs to be confirmed and documented in the
   upgrade notes.
5. Development and tests use the `proxies` argument of `OutgoingSession`,
   or mock responses (`responses` library, already used in
   `zerver/tests/test_slack_importer.py`), as existing tests do.
6. Organization users have no setting that changes what's reachable.
   Allowlisting is only in `/etc/zulip/zulip.conf`.

**Alternatives considered**: The PRD's direct session that bypasses the
proxy (rejected in the spec's Assumptions); in-process IP checks without
Smokescreen (duplicates Smokescreen, is vulnerable to DNS rebinding unless
it pins the IP, and production already depends on Smokescreen).

---

## R6. Storing source credentials (FR-007)

**Findings**: Zulip has no generic encrypted model field.
`push_registration_encryption_keys` (`zproject/computed_settings.py`,
`scripts/setup/generate_secrets.py`) is a precedent for a server secret
used with PyNaCl, and PyNaCl is already a dependency (`uv.lock`:
`pynacl`, `cryptography`).

**Decision**:

- Add a new secret, `history_import_credentials_key`: 32 random bytes,
  base64-encoded, created by `generate_secrets.py` for new installs and
  upgrades, and exposed as `settings.HISTORY_IMPORT_CREDENTIALS_KEY`.
- `HistoryImport.encrypted_credentials` is a `BinaryField`, sealed with
  `nacl.secret.SecretBox`. The plaintext is a JSON object such as
  `{"slack_bot_token": ...}` or `{"graph_token": ...}`.
- Credentials are never serialized. They're not in any API response,
  event, log line or Notification Bot DM. API responses include only
  `has_credentials: bool`.
- A single helper in `zerver/actions/history_imports.py`,
  `do_set_history_import_status`, moves an import to a final status
  (`completed`, `failed`, `cancelled`, `declined`). In the same transaction
  it sets `encrypted_credentials = None`. Tests assert this for each final
  status.
- The Slack token is validated at setup with the existing
  `check_token_access` scopes, run through the import session.

**Alternatives considered**: Deriving a key from `SECRET_KEY` (rotating
`SECRET_KEY` would then destroy pending imports, and it mixes purposes);
storing plaintext with access control only (doesn't meet FR-007).

---

## R7. Scheduling, the approval-to-start path, and concurrency limits (FR-014, FR-037)

**Findings**:

- `deliver_scheduled_messages` is a loop management command run once per
  deployment, from `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`.
- Queue workers use `@assign_queue`. Puppet's `$base_queues` and the
  `<queue>_workers` setting control how many processes there are
  (`puppet/zulip/manifests/app_frontend_base.pp`,
  `supervisor/zulip.conf.template.erb`).
- `deferred_work_high_latency` already runs the Slack realm import. A run
  can take hours (11 hours for 118 GB), and running it there would block
  realm exports and other deferred work.

**Decision**:

- New management command, `deliver_scheduled_history_imports`. It loops
  once a minute and is added to `zulip-once.conf`. Each pass, in one
  transaction, it:
  1. locks the eligible `HistoryImport` rows with `select_for_update()`.
     A row is eligible if its status is `approved` and
     `scheduled_start <= now()` (a null `scheduled_start` means "as soon
     as approved");
  2. counts imports in `queued`/`running` (server-wide limit
     `settings.HISTORY_IMPORT_MAX_CONCURRENT_RUNS`, default 2;
     per-realm limit 1);
  3. moves up to the free slots to `queued`, oldest approval first,
     skipping realms that already have one queued or running;
  4. enqueues `{"history_import_id": id}` with `queue_event_on_commit`
     on the new `history_imports` queue.
- New queue worker, `zerver/worker/history_imports.py`
  (`@assign_queue("history_imports")`). It's added to puppet
  `$base_queues`, and its default process count is 2
  (`history_imports_workers`), so 2 runs can happen in parallel. The
  database limit in the scheduler is authoritative, even if an operator
  changes the process count.
- An "approved after its scheduled time has passed" import is eligible
  straight away (edge case).
- The per-realm limit also covers "a second approved import waits until
  the first finishes".

**Alternatives considered**: Putting runs on `deferred_work_high_latency`
(blocks exports; one process); a cron job (no once-per-minute loop
pattern; `zulip-once` already exists for this); PostgreSQL advisory locks
(the row locks plus the status counts are enough and easier to test).

---

## R8. Resuming without duplicates (FR-037, edge case "run is interrupted")

**Decision**:

- The run has these phases: `downloading_archive`, `converting`,
  `downloading_files`, `writing`. The archive download and conversion go
  to a working directory that's specific to the import,
  `<tmp>/history_import/<id>/`. If the worker restarts in those phases,
  the directory is deleted and the phase starts again. Nothing has been
  written to the realm yet.
- In the `writing` phase, the order is:
  1. users;
  2. role changes;
  3. channels;
  4. subscriptions;
  5. DM groups;
  6. emoji;
  7. messages, in batches of 1000 by sent time;
  8. reactions and attachments with their messages.

  Each step and each batch is one `transaction.atomic()`, and each records
  a mapping row:
  - `HistoryImportUser`, `HistoryImportChannel`, `HistoryImportMessage`;
  - each with a unique `(history_import, source_key)`.

  It also advances `HistoryImport.progress["writing"]` in the same
  transaction. On resume, rows that already have a mapping are skipped.
  So a batch commits completely or not at all, and no message, account or
  subscription is created twice.
- Uploads are written to storage before the batch transaction that
  creates their `Attachment` rows. If the batch rolls back, the orphan
  files are removed by the existing orphan-attachment cleanup
  (`zerver/actions/uploads.py:do_delete_old_unclaimed_attachments`). The storage path is based on the
  import ID and source key, so a retry overwrites the same file.
- A redelivered queue event for an import already in `running` resumes it.
  An event for an import in a final status is ignored. This follows the
  redelivery handling in `zerver/actions/data_import.py:import_slack_data`.
- A heartbeat, `HistoryImport.last_progress_at`, is updated every batch.
  The scheduler re-enqueues a `running` import whose heartbeat is older
  than 30 minutes, so a run stuck after a crash is picked up again.

---

## R9. Imported messages produce no notifications, unreads, mentions or edit history (FR-028, SC-007)

**Decision**: The merge writer bulk-inserts `Message` and `UserMessage`
rows directly, as `import_realm.py` does. It doesn't call
`do_send_messages`, so it skips the notification paths:

- missed-message emails and push (`missedmessage_*` queues);
- `send_event` for messages;
- alert words;
- outgoing webhooks and embedded bots;
- link embedding;
- `do_update_message` (so no edit history).

Details:

- `UserMessage.flags`: imported rows get `read`. They never get
  `mentioned`, `stream_wildcard_mentioned`, `topic_wildcard_mentioned`,
  `has_alert_word` or `is_private`-derived notification flags. They keep
  `is_private` where it applies, and `starred` where the converter sets it
  (FR-029). Rendered mention markup is kept, so the message looks the
  same; only the flags are left off. That keeps the messages out of
  *Mentions*.
- `UserMessage` rows are created for every recipient, **including**
  long-term-idle users. Otherwise soft reactivation
  (`zerver/lib/soft_deactivation.py:add_missing_messages`) would later
  add the imported messages to those users' views as unread.
- No `edit_history`, `last_edit_time` or `last_moved_timestamp` is set.
- Because nothing marks them, imported messages look like any other
  message (FR-028). They're traced through `HistoryImportMessage` (R13).
- After the write phase, the run:
  1. updates `Stream.first_message_id` and `subscriber_count`
     (`set_subscriber_count_for_channels`, adapted per stream);
  2. clears the per-realm message caches it needs to;
  3. sends one `history_import` "completed" event (see
     [contracts/events-and-notifications.md](./contracts/events-and-notifications.md)).

  Clients see imported history when they next fetch messages. Already-open
  message lists aren't live-updated with history; this was accepted
  because the messages are old and read.

---

## R10. Matching people, creating accounts, and roles (FR-019 to FR-021, US4)

**Findings**:

- The converters write `zerver_userprofile` with `delivery_email` and a
  **Zulip** `role`. These roles don't match the spec's role table:
  - `mattermost.py:process_user` maps `team_admin` to
    `ROLE_REALM_OWNER`;
  - Slack maps primary and workspace owners to owner.
- Users with no email become `is_mirror_dummy` with a synthesized address
  (`import_util.py:get_domain_name_for_import`, `SlackBotEmail`).

**Decision**:

- Each converter is changed to also write the **source role** in its
  output, in a new optional key on each user record, `source_role`, using
  the role names in the spec table. The command-line conversion, which
  doesn't read the key, is unaffected. `zerver/lib/history_import/roles.py`
  holds the spec's role table as one mapping, `SOURCE_ROLE_TO_ZULIP_ROLE`,
  with a test asserting that no value is `ROLE_REALM_OWNER`.
- Matching:

  ```
  existing = UserProfile.objects.filter(realm=realm, delivery_email__iexact=email)
  ```

  This uses the real address, even when the email visibility setting
  hides it. Two source people whose emails differ only in case map to the
  same account. People with no email, and mirror dummies, aren't matched.
- New accounts:
  - created with `zerver/lib/create_user.py:create_user_profile`
    (via `bulk_create_users`-style batching) and an unusable password;
  - `is_active` comes from the source, so deleted or deactivated people
    are inactive;
  - full name, time zone and avatar come from the source (avatars are
    downloaded through the import session);
  - default user settings come from `RealmUserDefault`;
  - no `ScheduledEmail` welcome or invitation is enqueued;
  - system group membership comes from
    `import_realm.py:add_users_to_system_user_groups`;
  - a `USER_CREATED` audit entry is written with
    `extra_data={"history_import_id": id}`;
  - a `realm_user` add event is sent for each account.
- Matched accounts:
  - only the role can change, to `min(current_role, mapped_role)`
    numerically (`ROLE_REALM_ADMINISTRATOR=200 <` member `400`, so the
    higher of the two privileges wins);
  - the change goes through `zerver/actions/users.py:do_change_user_role`,
    so events, group membership and audit log are handled, with
    `acting_user=None` and the import ID in `extra_data` (FR-030);
  - nothing else on the account is touched, and
    `do_deactivate_user`/`do_reactivate_user` are never called (FR-020).
- Bots in the source: their messages are attributed to a new, deactivated
  account, as with a mirror dummy. Zulip bots aren't created.
- Seat limits on Zulip Cloud: the preview computes the number of new
  **active** accounts. It calls
  `corporate/lib/registration.py:check_spare_licenses_available` when
  `settings.CORPORATE_ENABLED`, and submission is blocked if that fails.
  This is checked again at run start.

---

## R11. Merging channels, privacy, and names (FR-022 to FR-024, US5)

**Decision**: `zerver/lib/history_import/channels.py:plan_channel_mappings`
is a pure function, used by the preview and the run. For each non-excluded
source channel it normalizes the name with the converter's rule, then:

1. It looks for an **active** (non-archived) `Stream` in the realm with
   `name__iexact`.
2. It merges only if both conditions hold:
   - the source channel is public, or the Zulip channel is private
     (`invite_only=True`; a web-public or public target for a private
     source isn't allowed);
   - the Zulip channel isn't private, or the creator is an owner, or
     `is_user_in_can_administer_channel_group(stream, creator)` is true.
3. Otherwise it creates a new channel with a free name:
   - `"<name> (imported)"`, then `"<name> (imported 2)"`, and so on;
   - truncated to `Stream.MAX_NAME_LENGTH` while keeping the suffix;
   - checked case-insensitively against all streams, including archived
     ones.

   The reason (`private_source_public_target`,
   `cannot_administer_private_target`, `archived_name_clash`) goes in the
   preview.
4. New channels are created with
   `zerver/lib/streams.py:create_stream_if_needed`, using the source
   description and privacy, and the realm defaults for everything else. No
   announcement message is sent. Merged channels aren't changed at all.

Subscriptions:

- The members at export time are subscribed with
  `zerver/actions/streams.py:bulk_add_subscriptions`, with
  `acting_user=None` and the import ID in the audit log `extra_data`.
  Notification messages aren't sent; those are sent only by the
  `views/streams.py` code paths.
- Former members aren't subscribed. The converters' `zerver_subscription`
  only lists current members; a test checks this per converter.
- Guests are subscribed only if the import's creator could subscribe them.
  The run uses
  `zerver/lib/streams.py:filter_stream_authorization_for_adding_subscribers`,
  the check used by `add_subscriptions_backend`, run as the creator. Guests that are refused are listed in the preview as
  "not subscribed".
- Deactivated accounts get inactive subscriptions
  (`Subscription.is_user_active=False`), as in
  `fix_subscriptions_is_user_active_column`. That keeps their message
  history available if they're reactivated later.

---

## R12. Archive upload path (FR-005)

**Findings**: Uploading an archive for the "create organization from
Slack" flow goes through tusd (`zerver/views/tusd.py`,
`handle_preregistration_pre_create_hook`), with a size limit of
`MAX_WEB_DATA_IMPORT_SIZE_MB`, where `0` disables it. The web app uses
Uppy with tus (`web/src/portico/slack-import.ts`).

**Decision**:

- Extend `handle_tusd_hook` with a third kind of upload: metadata key
  `history_import_id`, authenticated as the logged-in user. The pre-create
  hook checks that:
  - the user may manage that import;
  - its status is `setup`;
  - the size is within `MAX_WEB_DATA_IMPORT_SIZE_MB`.

  The path is
  `history_import/<realm_id>/<import_id>/<random>/archive.zip`. The
  pre-finish hook records it in `HistoryImport.archive_upload_path_id`.
- If `MAX_WEB_DATA_IMPORT_SIZE_MB == 0`, the upload option isn't offered
  and only archive links can be used.
- The uploaded archive is deleted from storage when the import reaches a
  final status.

---

## R13. Tracing what an import did (FR-030, FR-036)

**Decision**:

- Mapping tables record every object an import created or merged into:
  - `HistoryImportUser`: source person to user, with `created` or
    `matched`, and the role before and after;
  - `HistoryImportChannel`: source channel to stream, with `created` or
    `merged`;
  - `HistoryImportMessage`: source key to message.

  These tables are also the resume keys (R8). Owners can see them through
  the import detail API. They allow a later rollback tool, but none is
  built (non-goal).
- New `AuditLogEventType` values in `zerver/models/realm_audit_logs.py`,
  in a new `HISTORY_IMPORT_*` block:

  | Event | Value |
  |-------|-------|
  | `HISTORY_IMPORT_CREATED` | 1001 |
  | `HISTORY_IMPORT_SUBMITTED` | 1002 |
  | `HISTORY_IMPORT_APPROVED` | 1003 |
  | `HISTORY_IMPORT_DECLINED` | 1004 |
  | `HISTORY_IMPORT_LINK_UPDATED` | 1005 |
  | `HISTORY_IMPORT_STARTED` | 1006 |
  | `HISTORY_IMPORT_COMPLETED` | 1007 |
  | `HISTORY_IMPORT_FAILED` | 1008 |
  | `HISTORY_IMPORT_CANCELLED` | 1009 |
  | `HISTORY_IMPORT_SCHEDULE_CHANGED` | 1010 |

  Each has `extra_data` with `history_import_id` and summary counts.
  `acting_user` is NULL for automatic steps. User, role and subscription
  audit entries written during a run carry `history_import_id` in
  `extra_data`.

---

## R14. Server and organization settings (FR-001, FR-003)

**Decision**:

- Server setting `HISTORY_IMPORT_ENABLED: bool = False` in
  `zproject/default_settings.py`. Zulip Cloud's settings set it to `True`.
  It's documented in `zproject/prod_settings_template.py`, together with
  the requirement to use the outgoing proxy (R5).
- `HISTORY_IMPORT_MAX_CONCURRENT_RUNS: int = 2`.
- Rollout to Cloud design partners: a server setting
  `HISTORY_IMPORT_ENABLED_REALM_IDS: set[int] | None = None`, where `None`
  means all realms. It's used only before general availability and
  deleted after. This is simpler than a new realm column for a temporary
  gate.
- Realm setting `can_import_history_group`:
  - a `ForeignKey(UserGroup)` on `Realm`;
  - `GroupPermissionSetting(allow_nobody_group=True,
    allow_everyone_group=False,
    default_group_name=SystemGroups.ADMINISTRATORS)` in
    `Realm.REALM_PERMISSION_GROUP_SETTINGS`;
  - only owners can change it, enforced in `zerver/views/realm.py` like
    `can_create_web_public_channel_group` and `can_manage_billing_group`;
  - it follows the pattern of the
    `92672c1339 settings: Add can_set_topics_policy_group realm setting`
    commit: migrations (add a nullable field, backfill with the realm's
    Administrators group, make it non-null), API docs, events and
    frontend.
- When `HISTORY_IMPORT_ENABLED` is off, the endpoints return a JSON error,
  `"History import is not enabled on this server."`. The settings page
  isn't registered, and `deliver_scheduled_history_imports` doesn't start
  any import. Pending imports stay pending and don't run (edge case
  "Feature disabled").
- `can_import_history_group` is still returned in `/register` when the
  feature is off, so the API shape doesn't depend on settings. Clients use
  `realm_history_import_enabled` (a new `/register` field) to decide
  whether to show the page.

---

## R15. Who can view and act, re-checked at each action (FR-002, FR-013, FR-033, FR-018)

**Decision**:

- `zerver/lib/history_import/permissions.py` has one function per action:
  - `can_view_history_imports`, `can_create`, `can_edit_pending`,
    `can_approve` and `can_cancel`;
  - each is a pure function of (user, import), based on
    `user_has_permission_for_group_setting(realm.can_import_history_group,
    user, ...)` and `is_realm_owner`;
  - they encode the FR-033 table, which is the only place the rules live;
  - every view calls them, and a table-driven test covers every cell of
    FR-033.
- At run start (FR-018), the worker checks, in this order:
  1. the feature is still enabled;
  2. the creator is still active and (an owner, or in
     `can_import_history_group`);
  3. an approval exists (`approved_by` set, or `submitted_by_owner`);
  4. the fingerprint still matches.

  If check 2 fails, the status is `cancelled` with reason
  `creator_lost_permission` (edge case). Otherwise a failure gives status
  `failed`. In both cases owners and the creator are notified.
- Guests can never be in `can_import_history_group`. Because the setting
  isn't `allow_everyone_group`, and the guest check is in
  `user_has_permission_for_group_setting`, guests aren't allowed.

---

## R16. Excluded channels are frozen after submission

**Decision**: `excluded_source_channel_ids` can only be edited while the
status is `setup` or `preview_ready`. The API returns
`"Excluded channels can't be changed after submission."` for any later
status (US3 scenario 7). If an import goes back to `previewing` because of
a link with a different archive (R4), its exclusions are kept only where
the source channel ID is still present. It then needs submission or
approval again.

---

## R17. Timestamps in the future

**Decision**: The preview fails if any message's timestamp is later than
the time the preview was built. The run fails before writing if any
message's timestamp is later than `submitted_at`. The failure reason names
the first offending source channel and timestamp. The spec says such
messages are "rejected as malformed". Rejecting the whole archive is the
safer reading, because skipping them would silently import an incomplete
history.

---

## R18. Custom emoji name clashes (FR-029)

**Decision**: Before inserting `RealmEmoji` rows, names that already exist
(active) in the realm are dropped. Message rendering then resolves those
names to the realm's existing emoji. `re_map_realm_emoji_codes` maps
`Reaction` rows for clashing names to the existing emoji's ID.

---

## R19. Duplicate import warning

**Decision**: `HistoryImport.source_workspace_id` holds:

- the Slack team ID (from `team.info`, or `channels.json` metadata);
- for Mattermost, the team name;
- for Teams, the tenant ID from the export.

The preview sets `warnings: ["previous_import_from_same_workspace"]` when
the realm already has a `completed` import with the same source and
workspace ID.

---

## R20. Notification Bot DMs and links (FR-008, FR-012, FR-035)

**Decision**:

- Messages are sent with
  `zerver/actions/message_send.py:internal_send_private_message` from
  `get_system_bot(settings.NOTIFICATION_BOT, realm.id)`. The text is
  translated in each recipient's language, with
  `override_language(user.default_language)`, as other Notification Bot
  messages are.
- Every message links to
  `/#organization/import-history/<id>`. Approve and Decline are buttons on
  that page, not links that perform an action, so a link can't trigger an
  action by itself (CSRF-safe).
- The DM lists at most 20 role raises and 20 failed files, then says "and
  N more". The full lists are on the page and in the API.

---

## R21. API shape and feature level (FR-038)

**Decision**: REST endpoints under `/api/v1/realm/history_imports`
(see [contracts/rest-api.md](./contracts/rest-api.md)), documented in
`zerver/openapi/zulip.yaml`. Changes are recorded with
`api_docs/unmerged.d/ZF-*.md` (double-entry changelog,
`.claude/rules/api-changelog.md`). Real-time updates use a new
`history_import` event type (op `add`/`update`/`remove`), sent to owners
and members of `can_import_history_group`, following the `realm_export`
event pattern (`zerver/actions/realm_export.py:notify_realm_export`).

---

## R22. Frontend

**Decision**:

- A new **Organization settings → Import history** section:
  - `web/src/settings_history_imports.ts`;
  - templates `web/templates/settings/history_imports_admin.hbs`, a list,
    and the import detail and preview panel;
  - registered in `web/src/settings_sections.ts` and `web/src/admin.ts`,
    like `data-exports-admin` and `settings_exports.ts`.
- The archive upload reuses the Uppy and tus setup from
  `web/src/portico/slack-import.ts`.
- Scheduled time uses the existing flatpickr date-time picker
  (`web/src/flatpickr.ts`) in the viewer's time zone, and is sent as a UTC
  timestamp.
- The `can_import_history_group` picker goes in
  `organization_permissions_admin.hbs` through the existing group-setting
  widget (`settings_components`, `group_setting_pill`).
- The approve, decline and cancel actions use `confirm_dialog`.
- The UI is checked with the `visual-test` skill.

---

## R23. Help center

**Decision**:

- New article,
  `starlight_help/src/content/docs/import-history-into-existing-organization.mdx`.
- Update `import-from-slack.mdx`, `import-from-mattermost.mdx` and
  `import-from-microsoft-teams.mdx` to link to it, replacing "email
  support to delete your organization".
- Add the new permission to `starlight_help`'s roles and permissions
  pages.
- Self-hosted docs: in `docs/production/`, document `HISTORY_IMPORT_ENABLED`,
  the proxy requirement and `[http_proxy] allow_addresses` for private file
  hosts.
