# Research: History Import into an Existing Organization

**Feature**: `001-history-import` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question raised while filling in
the plan's Technical Context. Nobody was available to answer questions, so each
item records the decision taken, why, and what else was considered. Items marked
**Spec deviation** change or narrow a requirement in `spec.md` and must be
confirmed by the product owner before implementation is merged.

All code references below were checked against this checkout
(`ZULIP_VERSION = "14.0-dev+git"`, `API_FEATURE_LEVEL = 526`, latest migration
`zerver/migrations/0818_usersetting_web_right_click_opens_message_actions_menu.py`).

---

## R1. Pipeline shape: reuse converters, add a "merge writer"

**Decision**: Run the existing converters (`zerver/data_import/slack.py`
`do_convert_directory`, `mattermost.py` `do_convert_data`,
`microsoft_teams.py` `do_convert_directory`) unchanged in what they produce: the
standard Zulip export layout (`realm.json`, `messages-*.json`, `uploads/`,
`emoji/`, `avatars/`) in a per-import working directory. Then a **new merge
writer** (`zerver/lib/history_import/merge.py`) reads that layout and writes it
into the *existing* realm, remapping users, channels, recipients, DM groups,
messages, attachments, reactions and emoji to existing or newly created rows.

**Rationale**:
- The converters already encode the per-source rules the spec defers to
  ("under the existing converters' rules": threads → topics, name
  normalization, placeholder senders, reactions, emoji).
- `zerver/lib/import_realm.py` `do_import_realm` creates a *new* realm and
  assumes it owns every ID; it can't merge. But its building blocks
  (`get_incoming_message_ids` with `sort_by_date`, `allocate_ids`,
  `bulk_import_user_message_data`, rendered-content fix-up) are reusable or
  serve as patterns.
- Keeping one intermediate format means the three sources share a single,
  well-tested merge path.

**Alternatives considered**:
- *Import into a temporary realm, then move rows into the target realm*:
  rejected. Moving rows between realms touches every realm-scoped table and
  cache, and is far riskier than writing once.
- *Per-source direct writers*: rejected; triplicates the subtle access-control
  logic (private channels, role increases).

---

## R2. Message ordering in merged conversations (**Spec deviation**, FR-028, US1-AS2, US1-AS4)

**Finding**: Zulip orders every message list by `Message.id`, not by
`date_sent`. Anchors, `first_unread`, narrow pagination
(`zerver/lib/narrow.py`), the web client's message lists and the mobile apps
all assume that ID order is chronological. New messages can only receive IDs
above every existing ID (`zerver_message_id_seq` is server-wide, shared by all
realms on Zulip Cloud).

**Decision**: Imported messages keep their original `date_sent`, and their IDs
are allocated in `(date_sent, source message key)` order (same approach as
`get_incoming_message_ids(sort_by_date=True)`), so **imported messages are in
sent-time order among themselves**. In a conversation that already had Zulip
messages (a merged channel topic or an existing DM conversation), the imported
block appears **after** the pre-existing Zulip messages in the message list,
while each message still shows its original send time.

Mitigations that keep the common case correct:
- Channel messages outside threads go to `imported from <source>` topics, and
  thread topics are derived from source thread text, so collisions with existing
  Zulip topics are rare. The preview counts the source topics whose name
  matches an existing topic in a merged channel, and the DM conversations that
  already have Zulip messages, and labels them "imported messages will appear
  after existing messages".

**Rationale**: Fully meeting FR-028 needs `date_sent`-based ordering across the
server, the API (anchors are message IDs), and every client. That's a
cross-subsystem, API-incompatible change, far bigger than this feature, and
AGENTS.md requires that such changes be discussed rather than made silently.

**Alternatives considered**:
- *Renumber existing messages*: rejected. Message IDs are in URLs, client
  caches, `UserMessage`, `Attachment.messages`, edit history, and external
  integrations.
- *Reserved low ID range for imports*: rejected. The sequence is shared by all
  realms, so there is no free range below existing messages.
- *Order by `date_sent` everywhere*: rejected for v1 (see above). Recorded as
  follow-up.

**Action**: The spec's FR-028 / US1-AS2 / US1-AS4 should be amended to
"in sent-time order among imported messages; shown after messages that already
existed in the same conversation". SC-006 (correct conversation, sender and
send time) is unaffected.

---

## R3. Reading archive links without copying them (FR-008, SC-005, US2-AS3)

**Decision**: Add `zerver/lib/history_import/archive.py` with a read-only,
seekable file object (`RemoteArchiveFile`) that serves `read()`/`seek()` via
HTTP `Range` requests through the History Import `OutgoingSession` (R6). Python's
`zipfile.ZipFile` accepts any seekable file object, so it reads the central
directory (table of contents) from the end of the archive and then only the
individual metadata members it opens. Nothing is written to disk.

- Requires the server to answer a `HEAD`/`Range: bytes=0-0` probe with
  `206 Partial Content`, `Accept-Ranges: bytes` (or a valid `Content-Range`) and
  a total length. S3, GCS, Azure Blob pre-signed URLs, and Dropbox/Google Drive
  direct links all do. If not, the preview fails with "The archive link's server
  doesn't support partial downloads. Upload the archive or use a different
  link."
- Small read-ahead buffer (1 MiB) to keep the number of round trips low.

**Metadata read per source in the preview**:

| Source | Read fully | Estimated from the central directory |
|--------|-----------|--------------------------------------|
| Slack | `users.json`, `channels.json`, `groups.json`, `mpims.json`, `dms.json`, `integration_logs.json` (if present) | message count (sum of uncompressed sizes of `<channel>/<date>.json` ÷ calibrated bytes-per-message), date range (from the `YYYY-MM-DD.json` member names), file count (sampled) |
| Mattermost | the `version`, `team`, `channel`, `user`, `direct_channel` lines of `import.jsonl` (streamed line by line; `post` lines are counted but not kept) | file count = members under `data/` |
| Microsoft Teams | `users/*.json`, `teams/*/channels.json` (layout expected by `microsoft_teams.do_convert_directory`) | message count from per-channel message JSON sizes, date range from member names/timestamps of the first/last records |

Message and file counts are labelled "estimated" in the UI, as the spec allows.

**Rationale**: Preview within 2 minutes regardless of archive size (SC-005); no
copy of a 118 GB archive before approval.

**Alternatives considered**: downloading the whole archive (violates FR-008);
asking the customer for a separate metadata file (more work for customers and
can't be checked against the archive).

---

## R4. "Same archive" identity on link update (FR-016, US5)

**Decision**: An archive's identity is
`(total size in bytes, SHA-256 of the raw central-directory bytes)`, stored as
`HistoryImport.archive_fingerprint` when the preview is built. The central
directory lists every member's name, size, and CRC-32, so any change to content
or layout changes the hash. Updating the link re-probes the new URL and computes
the same fingerprint (cheap, same range reads as R3).

- Same fingerprint: link replaced, and the preview, approval and schedule are
  kept.
- Different fingerprint: the update is **rejected** with a clear error
  ("This link serves a different archive than the one that was previewed.
  Create a new import for a different archive."). Rejecting is simpler and
  safer than silently resetting approval, and the spec allows either.
- At run start, the worker re-verifies the fingerprint before writing anything,
  so a URL whose content changed after approval fails the run instead of
  importing unreviewed content.
- Uploaded archives get the same fingerprint, computed from the stored file.

**Alternatives considered**: ETag (differs between S3 regions/copies and some
hosts omit it); full-content hash (requires downloading the whole archive).

---

## R5. Safe unpacking (Edge case: harmful archives)

**Decision**: Factor the checks in `slack.do_convert_zipfile` into a shared
`safe_extract_zip(zip_file, dest_dir, *, member_filter)` helper in
`zerver/data_import/import_util.py` (prep commit, no behavior change for Slack),
and use it for all three sources. It rejects:
- absolute paths, `..` components, backslashes and drive letters;
- symbolic links and other non-regular entries (`external_attr` mode bits);
- members whose resolved path isn't under `dest_dir`;
- a total uncompressed size above `HISTORY_IMPORT_MAX_UNCOMPRESSED_BYTES` or a
  compression ratio above 10× once over 1 GiB (the existing Slack rule);
- more than `HISTORY_IMPORT_MAX_ARCHIVE_MEMBERS` entries.

Extraction checks the actual decompressed bytes written (not just the declared
`file_size`), and stops as soon as a limit is exceeded. The working directory
is `IMPORT_TMPFILE_DIRECTORY/history-import-<id>/`.

---

## R6. Outbound requests and credential scoping (FR-034–FR-038, SC-008)

**Decision**:
1. A single `history_import_session` (`OutgoingSession(role="history_import",
   timeout=120, max_retries=Retry(total=3, backoff_factor=2, backoff_jitter=4,
   status_forcelist=[429, 500, 502, 503, 504]))`) is used for **every**
   History Import request: archive range reads, file downloads, and source
   APIs. `OutgoingSession` already routes through Smokescreen in production,
   which blocks internal and private addresses. Self-hosted admins can reach
   internal file hosts through the existing `[http_proxy] allow_addresses` /
   `allow_ranges` settings in `/etc/zulip/zulip.conf`
   (`puppet/zulip/manifests/smokescreen.pp`). Zulip Cloud's Smokescreen
   doesn't allow its internal ranges.
2. Credentials go through one helper,
   `credential_headers_for_url(source, url, credentials)`, which returns auth
   headers only when the URL is `https` and its host is in the source's vendor
   allowlist:
   - Slack: `slack.com`, `*.slack.com`, `files.slack.com`, `*.slack-edge.com`
   - Microsoft: `graph.microsoft.com`, `login.microsoftonline.com`,
     `*.sharepoint.com`, `*.sharepoint-df.com`
   - Mattermost: none (no credentials)

   Converters' file-download code (`UploadFileRequest.headers`) is changed to
   go through this helper instead of attaching tokens unconditionally. Redirects
   are followed manually, and the helper is re-applied on each hop, so a vendor
   URL that redirects to a third-party host doesn't carry the token there.
3. Existing direct `requests.get` calls in `zerver/data_import/slack.py`
   (`get_slack_api_data`, `check_token_access`) and
   `zerver/data_import/microsoft_teams.py` are switched to the data-import
   `OutgoingSession` (prep commit). This also hardens the existing
   new-organization import.
4. Requests blocked by Smokescreen return HTTP 407 with an
   `X-Smokescreen-Error` header. The downloader classifies these as
   `blocked_host` (FR-038), and the summary tells the admin which host to
   allowlist.

**Rationale**: The spec's Assumptions explicitly reject the PRD's
proxy-bypassing download session. Reusing Smokescreen keeps one SSRF control.

---

## R7. Per-file failure tolerance (FR-037, FR-038, US1-AS7, SC-009)

**Decision**: The converters already download files in `run_parallel(...,
catch=True)`. History Import passes a `failed_downloads` collector, so each
failure is recorded as `{source_url, message_source_key, reason}` with reason
`http_error | timeout | blocked_host | too_large`, instead of only being logged.
The converter output keeps a map `zulip_path_id → original_url`. The merge
writer replaces the Zulip upload link with the original URL in any message
whose file failed, and skips creating the `Attachment`. Retry policy is the
session's (3 retries with backoff, 120 s per attempt).

---

## R8. Encrypted source credentials (FR-009)

**Decision**: Store credentials as AES-GCM ciphertext
(`cryptography.hazmat.primitives.ciphers.aead.AESGCM`, already used in
`zerver/views/auth.py`) in `HistoryImport.encrypted_credentials` (`BinaryField`,
nullable). The 256-bit key is a new secret, `history_import_credentials_key`,
generated by `scripts/setup/generate_secrets.py` and read via `get_secret()`.
The associated data is the import's ID and realm ID, so ciphertext can't be
moved to another row. The field is set to `NULL` in the same transaction that
moves the import into a terminal state (completed, failed, cancelled, declined).
No serializer or API ever includes it. The API only returns
`has_credentials: bool`.

If the secret isn't configured, History Import is treated as disabled
(`is_history_import_enabled()` returns `False`).

**Alternatives considered**: Fernet (same library, but AES-GCM matches existing
code); deriving from `SECRET_KEY` (rotating `SECRET_KEY` would silently make
stored credentials unreadable, and it couples unrelated secrets).

---

## R9. Scheduling, the 2-run limit, and workers (FR-014, FR-017)

**Decision**:
- New queue `history_import` with worker `HistoryImportWorker`
  (`zerver/worker/history_import.py`, `MAX_CONSUME_SECONDS = None`), added to
  `puppet/zulip/manifests/app_frontend_base.pp` `$base_queues`. Two event types:
  `build_preview` and `run_import`. Previews are short, but they need network
  access, so they also run in a worker rather than in the request.
- New supervisor singleton `zulip_run_history_imports` (in
  `zulip-once.conf.template.erb`, like `deliver_scheduled_messages`), running
  `manage.py run_history_imports`. It loops every 60 seconds and, in one
  transaction with `select_for_update(skip_locked=True)`:
  1. counts imports with `status=RUNNING` server-wide;
  2. while fewer than `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` (default 2), picks
     the earliest-due `APPROVED` import with
     `scheduled_start_time <= now` (`NULL` = as soon as approved), sets it to
     `RUNNING`, and enqueues `run_import` with `queue_event_on_commit`.
- The cap is enforced in the database, so it holds whether workers run
  multi-process (`history_import_workers = 2` via the existing
  `$worker_counts` mechanism) or threaded.
- Worker death: the event is redelivered and resumes from the checkpoint (R10).
  The scheduler also marks a `RUNNING` import as failed if its
  `last_heartbeat` is older than 30 minutes.

**Alternatives considered**: `deferred_work_high_latency` (a multi-hour run would
block realm exports); running the import inside the scheduler daemon (one
crash takes down scheduling).

---

## R10. Batching and resume (FR-032, Edge case: run fails partway)

**Decision**: Messages from the converted output are globally sorted by
`(date_sent, source key)` and cut into batches of 1000. Each batch's
`Message`, `UserMessage`, `Reaction` and `Attachment` rows, and the
`HistoryImport.progress["last_committed_batch"]` update, are written in **one
transaction**. A redelivered or resumed run skips batches
`<= last_committed_batch`. Users, channels, subscriptions and emoji are created
before messages, in idempotent steps that look up the persisted mapping first
(`HistoryImport.person_mapping` / `channel_mapping` hold Zulip IDs once created).

Resume vs. FR-009 (credentials and uploaded archives deleted on failure): the
converted working directory holds no credentials and contains the downloaded
files. If a run fails **during writing**, that directory is kept for
`HISTORY_IMPORT_RESUME_RETENTION_DAYS` (default 7). The creator or an owner can
**Resume**, which re-runs only the writing phase from the checkpoint and needs no
new approval (same reviewed content). Failures before writing have written
nothing, so the remedy is a new import. Credentials and the uploaded archive
are still deleted at the failure point, as FR-009 requires.

No per-message "imported" marker is stored (FR-030 / Key Entities), so the
checkpoint is batch-based.

---

## R11. People: matching, creation, roles, notifications (FR-018–FR-022, US4)

**Decision**:
- **Match** by `UserProfile.objects.filter(realm=realm, delivery_email__iexact=email)`,
  including deactivated, bots excluded. Multiple source people with the same
  email (case-insensitive) map to one account and produce a `email_collision`
  preview warning.
- **Create** unmatched people with `do_create_user(password=None,
  acting_user=None, role=mapped_role, timezone=..., add_initial_stream_subscriptions=False,
  ...)`. Add a keyword-only `history_import: HistoryImport | None = None`
  parameter to `do_create_user` that:
  - skips signup notifications, Welcome Bot and invitation emails (none are sent
    for `password=None` users anyway, but signup-channel notifications are);
  - adds `{"history_import_id": id}` to the `USER_CREATED` audit log
    `extra_data`.
  Billing works as for any added user (`do_create_user` already updates the
  license ledger on Zulip Cloud).
- **Sign-up restrictions** (domain, disposable email) are not checked on
  creation; the preview counts mismatches (`email_not_allowed` warning).
- **No email** (bots, deleted users, some Teams guests): deactivated
  placeholder, `is_mirror_dummy=True`, email `<source-id>@<placeholder domain>`
  following `zerver/data_import/user_handler.py` conventions, never matched.
- **Source-deactivated, unmatched**: created, then `do_deactivate_user(...,
  acting_user=None)` with the import ID in audit data, and no notifications.
- **Matched accounts**: name, avatar, time zone, settings and active status are
  never written. Role becomes `max_by_privilege(current, mapped)` using
  `UserProfile.ROLE_*` privilege order (owner > admin > moderator > member >
  guest). Note that numerically, lower role values mean more privilege. Increases
  use `do_change_user_role(acting_user=None)` with import ID in audit data.
- **Role table** (FR-022) lives in one dict per source in
  `zerver/lib/history_import/roles.py`, with unit tests per row. Mattermost
  `team_admin → Moderator` and Slack Grid roles need the converters to expose
  raw source roles. Today they collapse them to `UserProfile.ROLE_*` internally
  (`slack.get_user_role` / Mattermost `get_user_role`), so we add a source-role
  field in the converter's user output.

---

## R12. Channels and subscriptions (FR-023–FR-025, Edge cases)

**Decision**:
- Source channel names are normalized by the converter's existing rules, then
  matched to an existing channel with `Stream.objects.filter(realm=realm,
  name__iexact=name)`, including archived channels. A merge into an archived
  channel is allowed and flagged in the preview (`merge_into_archived`).
- Multiple source channels that differ only by case merge into one channel and
  are listed together.
- New channels: `create_stream_if_needed(realm, name, invite_only=...,
  stream_description=..., acting_user=None)`. History is public to subscribers
  for new private channels, which matches source semantics.
- Merged channels: no setting is touched (FR-024).
- Subscriptions: current source members via `bulk_add_subscriptions(realm,
  streams, users, acting_user=None)`. That sends client events but no Notification
  Bot "you were subscribed" messages. Those are sent by the view, not the action.
  For merges into an existing **private** channel, nobody is newly subscribed. The
  people who would have been are recorded in
  `summary["not_subscribed_to_private_channels"]`.
- Preview naming of private channels the import manager can't access: shown as
  "an existing private channel" (uses existing `can_access_stream_metadata`
  helpers in `zerver/lib/streams.py`). Owners viewing the approval page see
  names (owners are realm admins).

---

## R13. Messages, DMs, notifications and flags (FR-026–FR-031)

**Decision**:
- Messages are rendered with the realm's Markdown processor, as
  `import_realm` does. They're bulk-inserted (no `do_send_messages`), so **no
  events, emails, push notifications, or outgoing webhooks** fire (FR-029).
- `UserMessage` rows: created for every subscriber of the target channel at
  write time, and for DM participants, all with the `read` flag. The flags
  `mentioned`, `stream_wildcard_mentioned`, `topic_wildcard_mentioned` and
  `group_mentioned` are **never set**, so messages don't appear in *Mentions*.
  `starred` is carried over where the converter provides it.
- No `edit_history`, `last_edit_time = None`. `sending_client` is the existing
  `ZulipDataImport` client (`DATA_IMPORT_CLIENTS`). That's internal only and not
  shown to users, so messages look like other messages (FR-030).
- DMs: the recipient is resolved through the same helper the send path uses
  (`get_recipient_for_direct_messages` / `get_or_create_direct_message_group`
  in `zerver/lib/recipient_users.py`), so imported DMs land in the existing
  conversation for that exact set of people (FR-027).
- Topics: converters already produce thread topics. The default topic changes
  from the converter's realm-import default to `imported from Slack` /
  `imported from Mattermost` / `imported from Microsoft Teams` via a new
  converter parameter (`default_topic_name`).
- Emoji (FR-031): `RealmEmoji` with a name that already exists in the realm is
  skipped (existing emoji wins). New ones are created with `author=None`.
  Reactions are remapped to emoji/user IDs.
- After all batches: update `Stream.first_message_id` for created/merged
  channels, flush per-realm message caches, and enqueue the existing
  `RealmCount` analytics backfill for the affected period if analytics are
  stale (follow-up if not trivially available).

---

## R14. Permission setting and access (FR-001–FR-004, US7)

**Decision**: New group-based realm setting `can_import_history_group`
(`ForeignKey("UserGroup", on_delete=RESTRICT)`), `GroupPermissionSetting(
allow_nobody_group=True, allow_everyone_group=False,
default_group_name=SystemGroups.ADMINISTRATORS)`. Only owners may change it,
enforced through the existing `require_realm_owner` handling for owner-only
group settings in `zerver/views/realm.py` (same as `can_manage_all_groups`'s
handling). Owners always have access (FR-002) regardless of group membership.
Access check: `user.can_import_history()` in `zerver/models/users.py`, which
returns `is_realm_owner or user_has_permission_for_group_setting(...)`.

Migration: one schema migration adding the nullable column, one data migration
populating it with each realm's Administrators system group, and a final
`AlterField` to non-null. This follows the pattern in
`docs/subsystems/schema-migrations.md` and prior `can_*_group` additions.

---

## R15. Feature gate and rollout (FR-005)

**Decision**: Server settings in `zproject/default_settings.py`:
- `HISTORY_IMPORT_ENABLED: bool = False`. `zproject/prod_settings_template.py`
  documents it for self-hosted servers. Zulip Cloud's settings set it to `True`.
- `HISTORY_IMPORT_ENABLED_REALMS: list[str] | None = None` (`None` = every
  realm; a list restricts it to those subdomains during the design-partner
  rollout).

`is_history_import_enabled(realm)` combines both with the presence of the
credentials key (R8). When it's false, the settings panel is hidden, endpoints return
`404`/"Feature not enabled", the scheduler doesn't start runs, and existing
records stay readable only through the database.

**Version note**: The spec targets "Zulip Server 13.0 / default on in 13.1".
This checkout is `14.0-dev`, so the feature ships in **Zulip 14.0**, disabled
by default on self-hosted servers. The API changelog uses the next feature
level after 526.

**Alternatives considered**: a `Realm` boolean column toggled from the
`/activity/support` panel. More flexible, but it needs a migration and support
UI for a temporary rollout. It can be added later if settings-file edits are too
slow for Cloud operations.

---

## R16. API surface and upload path (FR-006, FR-007)

**Decision**: Document new REST endpoints in `zerver/openapi/zulip.yaml` under
`/realm/history_imports` (see `contracts/rest-api.md`). They follow
`/export/realm` conventions (`zerver/views/realm_export.py`). Archive uploads
reuse the **tusd** resumable upload path already used for realm-creation Slack
imports (`zerver/views/tusd.py` `handle_preregistration_pre_create_hook`), with a
new hook branch for authenticated users with `can_import_history`. It enforces
`MAX_WEB_DATA_IMPORT_SIZE_MB` at pre-create, and the error message points to
archive links. The stored `path_id` is
`history-import/<realm_id>/<random>/archive.zip`.

Server-initiated notifications use Notification Bot DMs (`internal_send_private_message`
from `get_system_bot(settings.NOTIFICATION_BOT, realm.id)`), with templates in
`zerver/lib/history_import/notifications.py` (see `contracts/notifications.md`).

Clients get a new event `history_import` (`op: add | update`) sent to users
with access, so the settings panel updates live. The event is documented
in `zerver/openapi/zulip.yaml` and covered by `zerver/tests/test_events.py`,
following `realm_export` events.

---

## R17. Frontend

**Decision**: A new settings section **Organization settings → Import history**
(`web/src/settings_history_imports.ts`, templates
`web/templates/settings/history_imports_admin.hbs`,
`history_import_create_modal.hbs`, `history_import_detail.hbs`), modeled on
`web/src/settings_exports.ts` / `data_exports_admin.hbs`. Uses existing
`dialog_widget`, `ListWidget` and Uppy/tus upload code from the realm-creation
import page. The **Who can import history** dropdown is added to Organization
permissions using the existing group-setting pill widget
(`group_setting_pill.ts`, `settings_components.ts`). Tests: node tests for the
module's pure functions, plus `/visual-test` checks of every state (light/dark,
narrow widths, long channel names, a German locale).

---

## R18. Documentation

**Decision**: New help center article
`starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx`,
plus updates to `import-from-slack.mdx`, `import-from-mattermost.mdx`, and
`import-from-microsoft-teams.mdx` to link to it instead of "email support to
delete your organization". Rocket.Chat isn't covered. Add the self-hosted
setting and Smokescreen allowlist guidance in `docs/production/settings.md` and
`docs/production/deployment.md`, and add the API changelog entry in
`api_docs/changelog.md`.
