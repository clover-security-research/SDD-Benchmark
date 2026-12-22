# Research: History Import into an Existing Organization

**Feature**: `001-history-import-existing-org` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open question from the plan's Technical Context.
Nobody was available to answer questions while planning, so each decision
below was made by the planner from the spec, the existing code, and Zulip's
documented conventions. Decisions marked **⚠ Needs product sign-off** change
or narrow a spec requirement. Before `/speckit-tasks` is treated as final,
the PM and engineering lead should confirm them, either by running
`/speckit-clarify` or by editing the spec.

Code references use symbol names, not line numbers.

---

## R1. How imported messages are ordered among existing messages ⚠ Needs product sign-off

**Problem**: FR-027 and US1 scenarios 4–5 require imported messages to be
"ordered by sent time among existing messages in the same conversation".
Zulip orders messages by `Message.id`, not by `date_sent`, everywhere:

- The `GET /messages` docs (`zerver/openapi/zulip.yaml`) say the server
  "returns the matching messages, sorted by message ID".
- `zerver/lib/narrow.py` anchors, pagination (`id < anchor`), unread
  tracking, "first unread", `Stream.first_message_id` and the clients'
  message-list caches all assume that a higher id means a newer message.
  Even `anchor_date` is turned into an id boundary (`get_anchor_id_for_date`).
- `Message.id` comes from one server-wide sequence (`AbstractMessage.id` is
  an `AutoField`). Every id below the current maximum is already used, so an
  old message can't be inserted "below" existing messages.

So an imported message can only appear before a pre-existing message in the
same conversation if the existing message gets a new id.

**Options evaluated**:

| Option | Satisfies FR-027 literally | Cost / harm |
|---|---|---|
| A. Give pre-existing messages in the organization new, higher ids after the import ("re-sequence") | Yes | Breaks every permalink, `/near/<id>` link in message content, bookmark, integration that stored a message id (for example, bots that edit their own messages later), and mobile/web caches. It rewrites `UserMessage`, `Reaction`, `SubMessage`, `Attachment.messages`, `ScheduledMessage.delivered_message`, `Stream.first_message_id` and the search index for live data while users keep working. This contradicts US1 ("Nothing that already exists in Zulip is deleted or recreated") and SC-006. |
| B. Use negative or out-of-sequence ids for imported messages | Partly | Many API parameters are `NonNegativeInt`. Client code assumes positive ids. The blast radius covers the whole API surface. |
| C. Order message lists by `(date_sent, id)` | Yes | Re-architects narrow, unreads, events and every client. Far out of scope. |
| **D. Allocate fresh ids for imported messages in global sent-time order, and never renumber existing messages** | Among imported messages, and in every topic that holds only imported messages | Where a conversation already had Zulip messages, imported messages are listed after them, in their own sent-time order, with their original timestamps. |

**Decision**: **D**. The history importer sorts all converted messages by
`date_sent` (with the source's own order as the tie-breaker) into fixed-size
batches and allocates ids batch by batch with
`zerver.lib.import_realm.allocate_ids`, so imported ids increase with sent
time. Existing messages are never renumbered.

**Rationale**: Option A breaks the spec's own higher-priority guarantees
(US1, G4, SC-006: existing content must not be recreated or changed), and
Zulip treats permanent links as permanent. Under D, the common cases still
read in order:

- Unthreaded channel messages go to the new topic `imported from <source>`
  (FR-025), which holds only imported messages, so it is fully chronological.
- Slack and Mattermost thread topics come from the converters' thread rules.
  They are named from the thread's first message and date, so they almost
  never collide with existing Zulip topics.
- What remains out of order is DMs and group DMs that already had pilot
  messages (US1 scenario 5), channel-wide feeds of merged channels, and the
  Combined feed. In those views the imported block appears after the
  pre-existing messages. Zulip's date separators and per-message timestamps
  show the original dates.

**Spec changes to request**: Reword FR-027 to "ordered by sent time among the
other imported messages, and listed after any messages that already existed in
the same conversation". Update US1 scenarios 4 and 5 to match, and add the
behavior to the help-center article (FR-040).

**Alternatives considered**: A, B and C above. A could be revisited later as
an explicit, opt-in "re-sequence" operation for organizations with very
little existing history. It is out of scope here.

---

## R2. Where the merge importer lives, and how it relates to `do_import_realm`

**Decision**: Add a new package, `zerver/lib/history_import/`, that reads the
**same converted output** the existing converters produce (`realm.json`,
`messages-*.json`, `uploads/`, `emoji/`, `avatars/`), and **merges** it into an
existing `Realm`. `do_import_realm` (new-organization import) is not changed.

**Rationale**:

- The spec reuses "the existing Slack, Mattermost and Microsoft Teams
  converters" (Dependencies), and the converters' output format is the
  contract between conversion and writing.
- `do_import_realm` creates a realm, trusts `rendered_content` (Zulip-to-Zulip
  imports), and remaps every id through the module-global `ID_MAP`. Merging
  needs different rules for users (match by email), channels (match by name),
  DM groups (`get_or_create_direct_message_group`), roles (never lower) and
  flags (read only). Adding merge branches to `do_import_realm` would make a
  2,800-line function riskier for the new-organization flow, which the spec
  puts out of scope.
- Pure helpers in `zerver/lib/import_realm.py` are reused as-is or after
  small no-op prep refactors: `allocate_ids`, `bulk_import_model`,
  `fix_upload_links`, `fix_message_content_attributes` (on its re-render
  path), `fix_datetime_fields`, `process_emojis`/`import_uploads`
  (upload-writing parts), `create_image_attachments` and
  `validate_and_resolve_relative_path`.

**Alternatives considered**: (a) Extending `do_import_realm` with a
`merge_into: Realm` parameter. Rejected for the risk and readability reasons
above. (b) Sending each imported message with `do_send_messages`. Rejected
because it triggers notifications, unread counts and events (FR-028) and is
orders of magnitude too slow for 3 million messages (SC-002).

---

## R3. Matching people, and roles

**Decisions**:

- Matching uses `UserProfile.objects.filter(realm=realm, is_bot=False,
  is_mirror_dummy=False, delivery_email__iexact=email)`. This follows the
  existing `get_user_by_delivery_email` semantics, limited to humans.
  System bots live in the internal realm, so they can't match. Bots in the
  organization are excluded by `is_bot=False`.
- People with no usable email, and later duplicates of a shared email, get
  new accounts. These use a placeholder address that can't receive mail, built
  with the converters' existing per-source placeholder logic and the
  `get_domain_name_for_import()` domain, which doesn't deliver mail.
- **Roles are computed by the history importer from raw source role data, not
  taken from the converters' output.** The existing converters map roles for
  new organizations differently from FR-020. For example, Mattermost
  `team_admin` becomes Organization owner in `mattermost.py`
  (`is_team_admin` → `ROLE_REALM_OWNER`), and the Teams converter maps owners
  to `ROLE_REALM_OWNER`. The spec puts changes to the new-organization flow
  out of scope, so each source reader in `zerver/lib/history_import/sources/`
  implements FR-020's table:
  - Slack: `is_primary_owner`/`is_owner`, and the Grid
    `enterprise_user.is_owner` → Organization owner; `is_admin`, and Grid
    `enterprise_user.is_admin` → Administrator; `is_restricted` or
    `is_ultra_restricted` → Guest; otherwise Member.
  - Mattermost: `system_admin` → Administrator; `team_admin` → Moderator;
    `system_guest` → Guest; otherwise Member.
  - Teams: owner → Administrator; member → Member; guest → Guest.
- The new role is `max_role(current, mapped)`. Zulip role constants are
  ordered so that a numerically lower value is a higher role, so "higher" is
  computed with an explicit rank helper, not compared numerically by
  accident. Owner is capped to Administrator unless the approving or creating
  user is an owner. This is checked when the run starts, using
  `HistoryImport.approved_by.is_realm_owner` recorded at approval time.
  Changes are applied with `do_change_user_role(..., acting_user=<approver>,
  notify=False)`, so the audit log records them the usual way (FR-038).
  Deactivated accounts are skipped.
- New accounts use `do_create_user` with `password=None`,
  `tos_version=UserProfile.TOS_VERSION_BEFORE_FIRST_LOGIN`, the new
  `is_active` per FR-021, and no welcome email or invitation (see R9).
  `do_create_user` is used, not bulk creation, because the organization is
  live. It sends `realm_user` events, records `USER_CREATED` audit log
  entries, adds users to system groups and handles default channels. 2,300
  people is well within its cost.

**Alternatives considered**: Changing the converters' role mapping
everywhere. Rejected because it changes the new-organization flow, which is
out of scope.

---

## R4. Matching channels, subscriptions, DMs and topics

**Decisions**:

- Channel matching: `Stream.objects.filter(realm=realm, deactivated=False,
  name__iexact=source_name)`. Following FR-023, a private source channel that
  matches a public or web-public Zulip channel is not merged. It is created as
  a new private channel named `<name> (imported from <Source>)`, truncated to
  `Stream.MAX_NAME_LENGTH`, with a numeric suffix if that name is also taken.
  New channels are created with `create_stream_if_needed`, which takes the
  description, privacy and `history_public_to_subscribers` and records the
  audit log entries for created channels. Archived (deactivated) Zulip
  channels are never merge targets. Merging into an archived channel would
  hide the history, so a new channel is created instead.
- Subscriptions: `bulk_add_subscriptions(realm, streams, users,
  acting_user=<approver>)`. This records `SUBSCRIPTION_CREATED` audit log
  entries and sends the normal `subscription` events. The "you were subscribed
  by" Notification Bot DMs and new-channel announcements are sent by the view
  (`send_user_subscribed_and_new_channel_notifications` in
  `zerver/views/streams.py`), not by `bulk_add_subscriptions`, so the importer
  simply doesn't call that view helper. People who left the source channel
  aren't subscribed, because the converters already produce subscriptions
  only for current members.
- DMs: every converted direct-message recipient is resolved to the set of
  mapped Zulip user ids and then to
  `get_or_create_direct_message_group(sorted_ids)`. Since migration
  `0798_remove_userprofile_recipient_and_personal_recipients`, 1:1 DMs are
  also `DirectMessageGroup` rows, so this joins existing DM and group-DM
  conversations automatically (FR-026). Self-DMs map to the one-member group.
- Topics: Unthreaded channel messages use the topic
  `imported from <Source display name>` (`Slack`, `Mattermost`,
  `Microsoft Teams`). The converters already accept a thread mode, for example
  `convert_slack_threads=True`, and their non-thread topic constant is
  overridden by the history importer. Thread topics are used unchanged.

---

## R5. Rendering, flags and notification suppression (FR-028, FR-030)

**Decisions**:

- The history importer always sets `rendered_content = None` before calling
  `fix_message_content_attributes`, so every message goes through
  `render_message_markdown` with the target realm. Pre-rendered HTML from the
  archive is never used. This must be explicit, because
  `fix_message_content_attributes` trusts non-null `rendered_content` for
  Zulip-to-Zulip imports.
- Messages are written with `bulk_import_model(Message)`-style bulk inserts
  inside the batch transaction. This bypasses `do_send_messages`, so no
  events, push or email notifications, or outgoing webhooks are produced.
- `UserMessage.flags` = `read`, plus `is_private` for DMs (computed by
  `bulk_insert_ums`-style code). `mentioned`, `stream_wildcard_mentioned`,
  `topic_wildcard_mentioned` and `has_alert_word` are cleared, so nothing
  appears in Mentions and there are no unread counts. `starred` is kept where
  the converter set it (FR-029). `UserMessage` rows are created for the same
  recipients the existing converters choose. Soft-deactivated
  (`long_term_idle`) users are skipped, following
  `zerver.lib.soft_deactivation` rules, which is what keeps row counts
  manageable at 3 million messages.
- `edit_history` and `last_edit_time` are left null (FR-028: no edit history).
- Message `sending_client` = the existing `DATA_IMPORT_CLIENTS` client for the
  source.
- After completion, a `web_reload_client` event (`immediate=False`) is sent to
  the realm's users. Otherwise open web clients that have cached "found
  newest" message lists wouldn't see messages inserted without events.

---

## R6. Files, outgoing requests and credentials (FR-031–FR-034)

**Decisions**:

- **All** History Import HTTP traffic uses `OutgoingSession`
  (`zerver/lib/outgoing_http.py`), which forces requests through Smokescreen
  in production. There is no direct-connection session (see the spec's
  Assumptions). Internal hosts are allowed only through the existing
  `[http_proxy] allow_addresses` / `allow_ranges` settings in `zulip.conf`
  (documented in `docs/production/system-configuration.md`). The plan adds
  documentation only, no new mechanism.
- Two sessions are added in `zerver/lib/history_import/http.py`:
  - `history_import_credentialed_session`: role `history_import_source`.
    Requests go through `fetch_with_source_credentials(url)`, which checks
    `urlsplit(url)` on `https` against the source's **official host
    allowlist** before attaching the `Authorization` header:
    - Slack: `slack.com`, `files.slack.com`, `*.slack-edge.com`
    - Teams: `graph.microsoft.com`, `login.microsoftonline.com`,
      `*.sharepoint.com`
    - Mattermost: no credentials
  - `history_import_anonymous_session`: role `history_import_file`. It never
    sends credentials and is used for archive links and for files on other
    hosts.
  - Both disable automatic redirect following (`allow_redirects=False`) and
    follow at most 5 redirects manually. The credential check runs again on
    each hop, so a redirect from `files.slack.com` to another host drops the
    token. `requests` already strips `Authorization` on cross-host redirects,
    but checking explicitly keeps the guarantee easy to see and test.
- Retries: `urllib3.Retry(total=6, backoff_factor=2, backoff_jitter=4,
  status_forcelist=[429, 500, 502, 503, 504])`, copied from the existing
  `_data_import_session` in `zerver/data_import/import_util.py` (FR-034).
- Converter changes: today the Slack converter downloads only
  `files.slack.com` files and leaves other URLs as plain links. The Teams
  converter attaches the Graph token to `hostedContents` URLs. The converters
  get an optional `file_fetch_policy` parameter. Its default keeps today's
  behavior for the new-organization flow. The history import's policy (a)
  downloads files on any host through the anonymous session, (b) sends
  credentials only through `fetch_with_source_credentials`, and (c) records
  failures as `FileFailure(url_redacted, reason)` instead of raising. The
  original link stays in the message content.
- The upload quota is checked before each upload is written, using
  `check_upload_within_quota(realm, size)`. Files over quota keep their
  original link and are recorded as failures (reason `quota`). The preview
  estimates the total from the archive's file metadata (Slack `size`,
  Mattermost attachment sizes from the table of contents, Teams
  `hostedContents` not estimated) and compares it with
  `realm.upload_quota_bytes() - realm.currently_used_upload_space_bytes()`.
- Up to 8 parallel file downloads per import, following the scale targets.
  They use the converters' existing `run_parallel` / thread-pool download
  path with `processes=8`.

---

## R7. Archive by link: preview without a full copy, fingerprinting (FR-006, FR-007, FR-012)

**Decisions**:

- Every supported archive is a **zip** file: Slack exports, Mattermost bulk
  exports (`mmctl export create` produces a zip with `import.jsonl` and
  `data/`), and Teams exports, which are zipped as the existing
  `convert_microsoft_teams_data` docs describe. Non-zip archives are rejected
  as "not a valid export for the chosen source".
- `zerver/lib/history_import/remote_zip.py` provides `HTTPRangeFile`, a
  read-only, seekable file object backed by HTTP `Range` requests through the
  anonymous `OutgoingSession`. Python's `zipfile.ZipFile` accepts any
  seekable file object, so the preview reads only the end-of-central-directory
  record, the central directory, and the specific metadata entries it needs:
  - Slack: `users.json`, `channels.json`, `groups.json`, `dms.json`,
    `mpims.json`
  - Mattermost: the leading `version`/`team`/`channel`/`user`/
    `direct_channel` lines of `import.jsonl`, streamed until the first
    `post` line
  - Teams: `users/` and `teams/` metadata files

  Servers that don't support `Range` (no `Accept-Ranges: bytes`, or a `200`
  response to a range request) are rejected at setup with a clear error.
  Pre-signed S3, GCS and Azure links all support ranges.
- Upload archives go through the existing **tusd** path (`zerver/views/tusd.py`),
  so >1 GB uploads are resumable. The authenticated `pre-create` hook gains a
  branch for uploads whose metadata includes `history_import_id`. That branch
  checks that the user can manage the import and that the import is in
  `SETUP`, enforces `MAX_WEB_DATA_IMPORT_SIZE_MB` with the existing
  "exceeds the maximum file size for imports" message, extended to suggest an
  archive link (US6 scenario 5), and uses
  `path_id = f"import/history/{realm.id}/{secrets.token_urlsafe(18)}/archive.zip"`.
  It does **not** count toward the upload quota. The `pre-finish` hook records
  the path and starts the preview. Uploaded archives are read with the same
  zip code, through the upload backend (local file or S3 range reads).
- **Fingerprint**: `sha256` over: archive size in bytes, the raw bytes of the
  zip central directory, and the raw bytes of every metadata entry the
  preview read, in a fixed order. It is stored as `archive_fingerprint` (hex)
  plus `archive_size_bytes`. On a link update, the system recomputes the
  fingerprint with range reads before saving. On a mismatch, the import goes
  back to `PREVIEWING` and approval is cleared (FR-012). At run start, after
  the full archive is downloaded to the working directory, the system
  recomputes the fingerprint from the local file. On a mismatch, the run stops
  before writing anything, and the import returns to needing a preview and
  approval.
- Safety for malformed archives: the existing checks in
  `slack.do_convert_zipfile` (`..` components, 10× expansion over 1 GB,
  expected file-name patterns) are factored out into
  `zerver/lib/history_import/archive_safety.py` (a move-only prep commit
  first) and applied to all three sources during preview and before
  extraction. Extraction goes only into the import's working directory
  (`IMPORT_TMPFILE_DIRECTORY/history-import-<id>/`), and absolute paths and
  symlinks are rejected.
- Link validation: only the `https` scheme is accepted, with a hostname
  (no userinfo). A test `HEAD`/range request through the anonymous session
  runs at setup, so Smokescreen denials ("host that outgoing requests may not
  reach", US6 scenario 4) are reported as a clear error.

**Alternatives considered**: Downloading the whole archive for the preview.
Rejected because it violates FR-007 and SC-005 for 118 GB archives.

---

## R8. Encrypting credentials and archive links (FR-008, FR-009)

**Decisions**:

- Add a server secret, `history_import_encryption_key` (32 random bytes,
  base64), generated by `scripts/setup/generate_secrets.py` like other
  secrets, and read in `zproject/computed_settings.py` as
  `HISTORY_IMPORT_ENCRYPTION_KEY`. On upgrade, `generate_secrets.py` adds the
  missing secret; the existing secrets-upgrade path already handles this.
- Encryption uses PyNaCl `SecretBox`, which is already a dependency and is
  used in `zerver/lib/push_notifications.py`. A one-byte version prefix
  allows key rotation later. `zerver/lib/history_import/secrets.py` exposes
  `encrypt_json(dict) -> bytes` and `decrypt_json(bytes) -> dict`.
- Encrypted fields: `encrypted_credentials` (Slack token, or Teams tenant ID,
  client ID and client secret) and `encrypted_archive_url` (the full link).
  Plaintext column: `archive_url_redacted` (`scheme://host/path`, no query
  string or fragment).
- On any final state, `encrypted_credentials` is set to null in the same
  transaction as the status change (FR-008). `encrypted_archive_url` is kept
  so the creator and owners can see which link was used. Uploaded archive
  objects are deleted from storage through `delete_message_attachment(path_id)`,
  the same helper the preregistration flow uses. Deletion happens on
  COMPLETED, CANCELLED and DECLINED. A FAILED import keeps its upload for 7
  days so an owner can restart it, then a daily cleanup deletes it.
- Logging: the history-import code never formats credentials or full URLs.
  Log lines use `HistoryImport.id` and `archive_url_redacted`. A test asserts
  that the token value never appears in captured logs. This deliberately
  avoids the pattern in `zerver/actions/data_import.import_slack_data`, which
  logs `event["slack_access_token"]`. That is a separate pre-existing bug
  worth its own PR, and is not changed here.
- Queue events carry only `history_import_id`. Secrets are decrypted inside
  the worker, so RabbitMQ never holds them.

**Teams credentials**: A Graph *access* token expires within about 60–90
minutes, so it can't wait for a scheduled start. Teams imports collect
**tenant ID, client ID and client secret** for an app registration, and the
run exchanges them for a token with the OAuth2 client-credentials flow at
`login.microsoftonline.com`. Spec FR-005 says "Microsoft Graph credentials",
and this is the standard form. The token endpoint is part of Microsoft's
official service, so it is on the Teams credential host allowlist.

---

## R9. Account creation without emails

**Decision**: Call `do_create_user(email, None, realm, full_name, role=...,
timezone=..., acting_user=None, add_initial_stream_subscriptions=False,
enable_marketing_emails=False)`. Pass no `prereg_user`/`prereg_realm`, so no
invitation is consumed. `do_create_user` → `process_new_human_user` currently
sends the onboarding Notification Bot messages, enqueues welcome emails, and
posts "new user" notifications to the signup announcements channel. It also
fills recent history and subscribes default channels. The plan adds one
keyword-only flag, `from_history_import: bool = False`, threaded through
`do_create_user` → `process_new_human_user`. The flag skips welcome emails,
initial DMs, signup-channel announcements and default-channel subscriptions.
Channel subscriptions come from the source instead (FR-024). Audit log
`USER_CREATED`, system-group membership and `realm_user` events still happen
(FR-038). People who are deactivated or deleted in the source are created and
then immediately deactivated with `do_deactivate_user(user, acting_user=None)`
in the same transaction, so the audit log shows both steps the usual way.
Avatars and time zones come from the converted `zerver_userprofile` rows, and
avatar files go through the existing `process_avatars` upload helpers. People
sign in with the organization's existing methods, including password reset
(US4 scenario 2).

---

## R10. Background execution, scheduling and concurrency (FR-010, FR-017, FR-036)

**Decisions**:

- **Preview** jobs run on the existing `deferred_work_high_latency` path
  (`high_latency_queue_name()`), with a new event type
  `history_import_preview`. Previews are bounded (metadata-only reads), take
  about the same time as exports, and must not queue behind hours-long runs.
- **Runs** use a new dedicated queue, `history_import`, consumed by
  `zerver/worker/history_import.py` (`HistoryImportWorker`,
  `MAX_CONSUME_SECONDS = None`). Puppet adds it to `$base_queues`, with
  `@worker_counts['history_import'] = 2` on multiprocess servers. A run can
  take hours (SC-002 allows 4 hours), and must not block realm exports or
  Slack new-organization imports on `deferred_work_high_latency`.
- **Scheduler**: a new supervisor-run management command,
  `deliver_scheduled_history_imports`. It follows the
  `deliver_scheduled_messages` loop pattern and is added to
  `zulip-once.conf.template.erb`, `tools/run-dev`, `scripts/restart-server`
  and `scripts/stop-server`. Each minute it runs a `transaction.atomic`
  block that locks with `select_for_update(skip_locked=True)`, counts imports
  in `QUEUED`+`RUNNING`, and promotes the oldest due `APPROVED` imports
  (`scheduled_start_time <= now` or null, ordered by
  `(scheduled_start_time, approved_time, id)`) to `QUEUED` until there are 2.
  It then publishes `{"history_import_id": id}` to `history_import` on commit.
  This enforces "at most 2 per server, others wait in order" (FR-017)
  independently of the worker process count.
- **Worker idempotency**: The worker locks the row. It runs only if the
  status is `QUEUED`, or `RUNNING` with the same `run_attempt` (a redelivery
  after a crash). In both cases it resumes from the checkpoint.
- **Checkpointing (FR-036)**: The run's phases are `downloading_archive` →
  `converting` → `downloading_files` (inside conversion for Slack and Teams)
  → `writing`. Converted output is kept in
  `IMPORT_TMPFILE_DIRECTORY/history-import-<id>/converted/` with a
  `converted.ok` marker file, so a restart on the same host skips conversion.
  If the directory is missing, for example on another host, conversion runs
  again. That's deterministic, apart from upload path ids for files not yet
  written. Writing goes through the date-sorted batch files (R1). Each batch
  is written in **one transaction** that also stores
  `progress["last_written_batch"] = n`. A restart skips batches up to
  `last_written_batch`, so messages are never duplicated or lost. The
  people, channel and DM-group mappings are stored on the import row before
  writing starts, so restarts reuse the same Zulip ids.
- **Restart of a failed run** (owners only, per the spec's Assumptions): it
  moves `FAILED` → `APPROVED`, keeping `scheduled_start_time = None`, as long
  as the fingerprint check passes at run start. That check happens anyway.
  Because credentials are wiped on reaching a final state (FR-008), a restart
  of a Slack or Teams import requires the owner to re-enter credentials in
  the restart request. Mattermost needs none.

  ⚠ **Needs product sign-off**: FR-008 ("deleted once the import reaches any
  final state, including failed") combined with "restart continues from the
  last written batch" means restarts require re-entering credentials. The
  plan keeps FR-008 strict and asks for credentials on restart.

---

## R11. Permissions and server/org enablement (FR-001–FR-004)

**Decisions**:

- New realm group setting **`can_import_history_group`**, modeled exactly on
  `can_manage_billing_group`:
  - `GroupPermissionSetting(allow_nobody_group=False,
    allow_everyone_group=False, default_group_name=SystemGroups.ADMINISTRATORS)`.
    `allow_everyone_group=False` makes `user_has_permission_for_group_setting`
    exclude guests, which satisfies FR-003.
  - Migrations follow the three-step pattern of
    `0681_realm_can_manage_billing_group` /
    `0682_set_default_value_for_can_manage_billing_group` /
    `0683_alter_realm_can_manage_billing_group`: add a nullable FK, backfill
    the Administrators system group, then make it non-null.
  - Only owners can change it: add it to the
    `OrganizationOwnerRequiredError` list in `zerver/views/realm.update_realm`.
  - Web: shown under **Organization permissions** through
    `settings_config.ts` / `group_permission_settings.ts`, alongside
    `can_manage_billing_group`.
- "Import manager" = `user.is_realm_owner or
  user.has_permission("can_import_history_group")`, implemented once as
  `user_can_manage_history_imports(user)` in
  `zerver/lib/history_import/permissions.py` and used by every view, the tusd
  hook and the event recipients.
- **Server switch**: `HISTORY_IMPORT_ENABLED: bool = False` in
  `zproject/default_settings.py` (off for self-hosted), and
  `HISTORY_IMPORT_ENABLED_REALMS: list[str] = []` (realm `string_id`s) for the
  Zulip Cloud design-partner phase. Zulip Cloud's own settings set
  `HISTORY_IMPORT_ENABLED = True` at GA. The plan uses settings, not a
  `Realm` column, because per-org enablement is temporary and should
  disappear after the design-partner phase without a migration.
  `history_import_enabled_for_realm(realm)` returns `HISTORY_IMPORT_ENABLED
  or realm.string_id in HISTORY_IMPORT_ENABLED_REALMS`.
- The register response gets `realm_history_import_enabled` (bool), so the
  web app hides the settings page and the permission setting when it is off
  (US8 scenario 4). When the feature is off, every endpoint and the tusd hook
  raise a new `HistoryImportDisabledError(JsonableError)` with code
  `HISTORY_IMPORT_DISABLED` and HTTP 400. `zerver/lib/exceptions.py` has no
  generic "feature disabled" error to reuse.

---

## R12. Notifications, events, audit log (FR-014, FR-037, FR-038)

**Decisions**:

- Notification Bot DMs use `internal_send_private_message(sender=
  get_system_bot(settings.NOTIFICATION_BOT, realm.id), recipient_user=user,
  content=...)`, rendered in each recipient's `default_language` with
  `override_language`. This is the same pattern as `handle_realm_export_event`.
  Content contains the preview or summary counts and the link
  `/#organization/history-imports/<id>`. It never includes the archive link or
  credentials.
- A live-update event `history_import` (`op: "update"`) carries the
  serialized import. Full archive URLs are never included, so the same
  payload can go to all recipients. Recipients are active owners plus active
  non-guest members of `can_import_history_group`. It is sent with
  `send_event_on_commit`. The list endpoint is fetched when the page opens,
  as with `realm_export`. The list isn't part of `/register` state, so no
  `fetch_initial_state_data` changes are needed beyond
  `realm_can_import_history_group` and `realm_history_import_enabled`.
- New `AuditLogEventType` values in the next free range after the
  `REALM_*` 2xx block (exact numbers picked when implementing, avoiding any
  that are already in use): `HISTORY_IMPORT_CREATED`, `_SUBMITTED`,
  `_APPROVED`, `_DECLINED`, `_STARTED`, `_COMPLETED`, `_FAILED`,
  `_CANCELLED`. Each has `extra_data = {"history_import_id": id, ...counts}`
  and `acting_user` where a person acted. They are added to the realm-level
  audit log types where `REALM_EXPORTED` is listed.

---

## R13. Web UI and documentation

**Decisions**:

- New settings section **Import history** (`history-imports-admin`), placed
  next to **Export organization** (`data-exports-admin`) in
  `web/templates/settings_overlay.hbs`. It uses the
  `settings_exports.ts` / `data_exports_admin.hbs` / `admin_export_list.hbs`
  structure: new `web/src/settings_history_imports.ts` and templates
  `history_imports_admin.hbs`, `admin_history_import_list.hbs`, and a
  detail/preview panel. The create-import flow is a modal
  (`dialog_widget`), with uploads through the existing tus/Uppy upload code.
- Deep link `#organization/history-imports/<id>` opens the detail panel,
  which serves as the approval page, with **Approve** / **Decline** for
  owners. Access is checked on the server for every action (FR-015). The
  link alone grants nothing.
- Help center: a new article,
  `starlight_help/src/content/docs/import-history-into-existing-organization.mdx`.
  The four `import-from-*.mdx` articles link to it instead of telling readers
  to email support (FR-040). Rocket.Chat isn't supported by History Import, so
  its article only gets a sentence saying that. Production docs: a section in
  `docs/production/system-configuration.md` about `allow_addresses` /
  `allow_ranges` for internal file hosts, and the new settings in
  `zproject/prod_settings_template.py`.
- The visual-test skill (`.claude/skills/visual-test/SKILL.md`) is used to
  check the new settings pages in light and dark themes and at narrow widths.

---

## R14. Other edge cases

| Topic | Decision |
|---|---|
| Duplicate-source warning | Store `source_workspace_id` (Slack team ID, Mattermost team name, Teams tenant/team IDs) on the import. The preview warns when a `COMPLETED` import in the same realm has the same `(source, source_workspace_id)`. |
| Custom emoji name conflicts | Before inserting `RealmEmoji`, skip any imported emoji whose name already exists (active) in the realm. Messages keep `:name:` syntax, so they render with the existing Zulip emoji (FR-029). |
| Owner deactivated after approval | `approved_by` is kept (FK with `SET_NULL`). The completion DM goes to `realm.get_human_owner_users()` at send time. |
| Import manager loses permission | Edit checks run per request against current permissions. A run that was already approved isn't affected. |
| Excluded channels | Stored as source channel IDs. They're filtered out of the converted data before writing (channels, subscriptions, messages, attachments whose only messages are excluded). They're frozen at submit time: the API rejects changes when `status != PREVIEW_READY`. |
| Concurrent imports into one realm | Allowed, as long as they stay within the server limit of 2. People and channel matching runs at run start (not only at preview), inside the writing transaction for creation, so two runs can't create the same user or channel twice. Unique constraints such as `(realm, delivery_email)` and the channel-name uniqueness make a lost race fail fast, and the batch retry resolves it. |
| `Message.id` exhaustion | `AutoField` (int32). 3 million messages per import is negligible next to 2³¹. No change. |
