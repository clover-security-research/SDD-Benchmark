# Phase 0 Research: History Import into an Existing Organization

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions while this was written. Every item
below is a decision made from reading the repository; none was confirmed by a
person. Items that depart from the spec or need a human decision are collected
in [Open items for the PM and engineering lead](#open-items-for-the-pm-and-engineering-lead).

Findings about existing code were read from this checkout (`version.py` says
`14.0-dev`, `API_FEATURE_LEVEL = 526`); nothing was executed.

---

## R1. Overall architecture: reuse the converters, add a new writer

**Decision**: Keep the three existing converters (`zerver/data_import/slack.py`,
`mattermost.py`, `microsoft_teams.py`) as the only code that understands source
formats. They continue to produce a converted export directory. A new package,
`zerver/lib/history_import/`, reads that directory and writes it into the
existing organization. `do_import_realm` in `zerver/lib/import_realm.py` is not
used for History Import and is not changed in behavior.

**Rationale**:

- `do_import_realm` assumes an empty organization: it creates the `Realm` row,
  bulk-inserts users, channels, groups and settings with remapped IDs, and has
  no notion of matching existing rows. Teaching it to merge would put two very
  different code paths behind one 800-line function and put FR-069 (the
  new-organization import behaves exactly as before) at risk.
- The converters already implement FR-043 (thread to topic rules, the
  `imported from <source>` topic), FR-049 (reactions, emoji) and the role
  flags the mapping in FR-034 needs.
- Lower-level helpers in `import_realm.py` that do not assume an empty realm
  (`allocate_ids`, the ID remapping helpers, Markdown rendering in
  `fix_message_content_attributes`, `validate_and_resolve_relative_path`) are
  reused; any that need to be shared are moved in separate no-op prep commits.

**Alternatives considered**:

- *Extend `do_import_realm` with a "merge" mode*: rejected for the reasons
  above.
- *Write new converters that emit API-level operations*: rejected; duplicates
  thousands of lines of source-format knowledge.

**Converter changes needed** (each a small prep commit with existing tests
kept passing, default behavior unchanged):

1. Outbound HTTP goes through an injectable session and fetch callback instead
   of module-level `requests.get` and `_data_import_session` (see R3).
2. File downloads can be deferred: the converter records an
   `UploadFileRequest` plus the original URL and the message it belongs to,
   and History Import performs the downloads in its own phase. Slack already
   passes a `do_download_and_export_upload_file` callable; Mattermost and
   Teams get the same seam.
3. An opt-in flag makes the Slack converter queue files on hosts other than
   `files.slack.com` for download (FR-052). Without the flag they remain
   links, as today.
4. A metadata scan entry point per source returns people, channels,
   memberships, direct-message conversations, message-count estimate, file
   count and date range without converting messages (used by the preview).
5. The Teams converter attaches the Graph token to a URL taken from message
   content (`hosted_content_api_url`). History Import must only attach it when
   the host is Microsoft Graph (R3).

---

## R2. Message ordering among existing messages (FR-045) — spec conflict

**Finding**: Zulip orders messages by message ID everywhere: the message fetch
API (`zerver/lib/narrow.py` orders by `id` and anchors on IDs), the web and
mobile message lists, unread logic and topic ordering. `date_sent` is display
data. `find_date_anchor` translates a date into an ID precisely because the ID
is the ordering key. Message IDs are allocated from one server-wide sequence,
so every imported message necessarily gets an ID higher than every message
that already exists.

FR-045, Story 1 scenario 3 and Story 6 scenario 1 require imported messages to
sort by sent time *among existing messages in the same conversation*. That
cannot be delivered by an import: it would need either renumbering existing
messages (IDs are in links, clients' caches, edit history and other tables) or
changing the ordering key of the message API and of every client.

**Decision**: Imported messages are allocated IDs in ascending `date_sent`
order across the whole import, as the new-organization import does
(`get_incoming_message_ids(sort_by_date=True)`), and keep their original
`date_sent`. Consequences, stated plainly:

- Within any conversation that had no Zulip messages before the import, order
  is correct. This covers new channels, the `imported from <source>` topic and
  thread topics in merged channels (unless a topic of the same name already
  existed), and direct-message conversations with no prior Zulip history.
- In a conversation that already has Zulip messages (a direct-message
  conversation used during the pilot, or a topic whose name collides),
  imported messages appear **after** the existing ones, each showing its
  original date. FR-045's interleaving clause is **not met** for these.
- Views that order conversations by their latest message ID will treat
  imported topics as recently active immediately after an import.

To keep this from being a surprise, the preview reports the number of
direct-message conversations and topics that already contain Zulip messages,
and the help center article describes the behavior.

**Rationale**: It is the only option that fits inside this feature and does
not risk existing data. The alternative of silently claiming FR-045 would be
untrue.

**Alternatives considered**:

- *Order the message API by `(date_sent, id)`*: a server, API and client
  change across web, mobile and terminal apps; far outside this feature.
- *Renumber existing messages to make room*: unsafe and breaks links.
- *Skip direct-message conversations that already have Zulip history*: loses
  the history design partners asked for (Story 6); worse than odd ordering.

**Status**: Needs a product decision. See open item 1.

---

## R3. Outbound requests (FR-053 to FR-056)

**Findings**:

- `OutgoingSession` (`zerver/lib/outgoing_http.py`) sends requests through the
  Smokescreen proxy in production and requires timeouts. Smokescreen refuses
  non-public addresses at connect time. In development, and on self-hosted
  servers that set `http_proxy.host` to empty, there is no proxy.
- Smokescreen's `http_proxy.allow_addresses` / `allow_ranges` in
  `/etc/zulip/zulip.conf` open a destination for *every* feature (link
  previews, outgoing webhooks), so they are not a suitable way to satisfy
  FR-054, which wants an exception for History Import only.
- The converters call `requests.get` directly for the Slack and Graph APIs
  and use `_data_import_session` for files. The Slack converter does not send
  the bot token to file hosts today; the Teams converter sends the Graph token
  to a URL extracted from message content.

**Decision**: Add `zerver/lib/history_import/outbound.py` with two sessions,
both built on `OutgoingSession`:

1. **Untrusted-destination session** (archive links, file downloads, avatars
   and emoji from URLs in the export). Rules, enforced in the process:
   - scheme allowlist: `https` for archive links, `http`/`https` for files;
     URLs with embedded credentials are rejected;
   - the connection resolves the host, checks **every** resolved address, and
     connects to the checked address (so a second DNS answer cannot differ
     from the one that was checked). An address is acceptable if it is a
     public address, or if it falls inside
     `HISTORY_IMPORT_ALLOWED_INTERNAL_DESTINATIONS`;
   - redirects are not followed automatically; each hop is re-validated, with
     a small hop limit;
   - no source credentials are ever attached;
   - response size is capped by the caller (per-file upload limit, working
     space bound).

   Public destinations still go through Smokescreen where one is configured,
   so the existing protection stays in the path. Destinations matched by the
   server allowlist connect directly, because Smokescreen would refuse them.
   Where no proxy is configured, the in-process check is the protection.

2. **Vendor session** (Slack Web API; Microsoft Graph). Carries the source
   credential. Only connects to a fixed per-source host set (`slack.com` for a
   Slack bot token; `graph.microsoft.com` for Graph credentials), never
   follows a redirect to a different host, and refuses any URL from the export
   whose host is not in the set.

`HISTORY_IMPORT_ALLOWED_INTERNAL_DESTINATIONS` is a Django setting (list of
exact hostnames and CIDR ranges, default empty) set in
`/etc/zulip/settings.py`. It is not an organization setting and has no API.
Zulip Cloud leaves it empty.

Logged and displayed URLs go through one helper that drops userinfo, query
string and fragment (FR-067).

**Rationale**: Judging the address actually connected to, on every hop, is
what FR-053 asks for, and it must hold whether or not a proxy is deployed.
Keeping credentials in a separate session with a fixed host set makes FR-055
structural rather than a per-call-site check.

**Alternatives considered**:

- *Smokescreen only*: no protection where the proxy is off; no
  feature-scoped exception.
- *Smokescreen role-based ACLs* (the `X-Smokescreen-Role` header is already
  sent): Zulip's Smokescreen deployment does not configure role ACLs today;
  would add a deployment dependency and still not cover proxy-less installs.
- *Validate the URL's host once, then fetch normally*: open to DNS rebinding
  and redirects.

---

## R4. Recognising at run time what was previewed (FR-025 to FR-027)

**Decision**: Three layers.

1. **Archive fingerprint**, recorded at preview:
   - upload: SHA-256 of the stored file;
   - link: total size, plus SHA-256 of the zip central directory (which lists
     every entry's name, sizes and CRC-32), plus SHA-256 of every entry the
     preview read in full (the people, channel and membership files).

   At run time the downloaded archive is checked against the same values
   before anything is converted. A fresh link to the same file passes
   (FR-010); a different file does not (FR-026).

2. **People fingerprint**: SHA-256 over the sorted list of
   `(source id, lower-cased email, source role, active/deleted, is bot)` as
   obtained at preview (from the Slack API, the Mattermost archive, or the
   Teams export). Recomputed at run time and compared.

3. **The writer executes the approved plan, not the data.** The preview is
   stored as a structured plan (R5). At run time the plan is recomputed from
   the full converted data and the organization's current state. If the
   recomputed plan contains any account creation, role raise, channel merge or
   subscription to an existing channel that the approved plan does not, the
   run writes nothing and the import returns to setup. The writer then takes
   its list of accounts to create, roles to raise, channels to merge and
   people to subscribe from the **approved** plan, intersected with what is
   still valid (for example, a person deactivated in Zulip since approval is
   skipped).

**Rationale**: A link's content can change, and CRC-32 is not
collision-resistant, so the fingerprint is an early detector, not the control.
Layer 3 is the control for FR-027 and SC-008: the enumerated changes cannot
exceed the approved plan by construction.

Story 3 scenario 6 says an unlisted change "is not made"; this plan is
stricter (the whole run is returned for a new preview), which also satisfies
it and avoids half-applied imports.

**Alternatives considered**:

- *Hash the whole remote archive at preview*: means downloading 100 GB during
  setup, contrary to FR-009 and SC-006.
- *Snapshot the people list at preview and never re-fetch*: robust, but the
  spec asks for detection and re-approval; avatars and shared-channel users
  need the vendor API at run time anyway.

---

## R5. Preview

**Decision**: The preview is built by a queue worker and stored as a
versioned JSON plan on the import row, with a SHA-256 digest of its canonical
form. It contains, keyed by stable source identifiers:

- channels: `create`, `merge` (public into public, automatic), `conflict`
  (privacy differs, either side private, archived match, invalid or
  duplicate-by-case name) with its resolution, and `excluded`;
- people: matched account, new active, new deactivated (with reason: source
  deactivated, duplicate or missing email, email not permitted by
  organization rules);
- role changes, individually (FR-014);
- for each merge, the people who would be newly subscribed; names for
  existing private channels (FR-015); every guest's subscriptions (Story 5
  scenario 6);
- direct-message conversations, and how many already have Zulip messages
  (R2);
- estimates: messages, files, date range;
- warnings: same archive as a previous import, licence shortfall, message
  retention (R12), merges needing a second owner (FR-041).

Excluding a channel or resolving a conflict recomputes counts from the stored
plan without re-reading the archive.

**Reading a linked archive without a copy (FR-009, SC-006)**: the archive
must be a zip. A seekable reader issues HTTP `Range` requests through the
untrusted-destination session and is handed to `zipfile`, so only the central
directory and the metadata entries are fetched. Message counts are estimated
from entry sizes (Slack day files, Teams message files) or from a bounded
sample of the Mattermost `import.jsonl`; the date range comes from entry
names or the sample. A host that does not honor `Range` makes the preview
fail with a clear reason.

**What each viewer sees (FR-018)**: the stored plan is filtered per viewer
when serialized. For an existing private channel the viewer cannot see, only
"a channel with this name exists" is shown, and that viewer can resolve the
conflict only as "separate channel" or "exclude". Choosing "merge" into an
existing private channel requires the chooser to be able to see that channel
(subscriber or administrator). Owners approving see who gains access.

**Alternatives considered**: computing the preview on demand per request
(too slow; not a stable thing to approve); a dedicated `remotezip`
dependency (a small in-repo reader is needed anyway to use the guarded
session).

---

## R6. Storing source credentials and archive links (FR-011)

**Finding**: The existing Slack flow keeps the token in
`PreregistrationRealm.data_import_metadata`, puts it in the queue event and
logs it. `cryptography` (AES-GCM) is already a dependency
(`zerver/views/auth.py`).

**Decision**: Credentials and the archive link are stored encrypted with
AES-GCM in two binary columns on the import row. The key is derived from a
new entry in `zulip-secrets.conf` (`history_import_encryption_key`, created by
`scripts/setup/generate_secrets.py`), with the import ID as associated data.
They are never serialized to any API response, event, audit-log row,
notification or log line; API responses expose only `has_source_credentials`
and the archive link's host. Queue events carry only the import ID.
Credentials are cleared when the import completes, is declined, is cancelled,
or fails in a way that cannot be resumed. The uploaded archive and the working
directory are deleted at the same points.

**Rationale**: Database backups and replicas then do not hold usable tokens
or pre-signed links; nothing in RabbitMQ or logs does either.

**Alternatives considered**: plaintext JSON as the existing flow does
(fails "stored protected"); keeping secrets only in RabbitMQ events (lost on
restart, cannot survive days of waiting for approval or a schedule).

---

## R7. Lifecycle, scheduling and concurrency (FR-022, FR-023, FR-064)

**Decision**:

- States: `setup`, `previewing`, `preview_failed`, `awaiting_approval`,
  `approved`, `queued`, `running`, `completed`, `failed`, `cancelled`,
  `declined`. `setup` covers "preview ready, not yet submitted";
  `queued` is "due, waiting for a run slot". Transitions are in
  [data-model.md](./data-model.md).
- Two new queues with workers in `zerver/worker/`:
  `history_import_preview` (short jobs) and `history_import_run` (long
  jobs). A run can take hours; sharing `deferred_work_high_latency` would
  block data exports behind it, and previews must not wait behind runs
  (SC-006).
- A new supervisor-managed management command,
  `deliver_scheduled_history_imports`, modelled on
  `deliver_scheduled_messages`, is the single gate that starts runs. On each
  pass it takes approved imports whose start time has arrived (immediate
  starts have a start time of "now"), oldest approval first, and for each:
  re-checks that the feature is enabled, the creator may still import
  history and the approver is still an owner (FR-023); applies the server
  limit `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` (default 2) and one run per
  organization; then moves the import to `queued` and enqueues its ID.
- The run worker claims the import with a row lock and records a heartbeat,
  so a redelivered event or a second worker cannot run the same import twice.

**Rationale**: RabbitMQ's consumer timeout is already disabled in Zulip's
configuration because workers acknowledge only after finishing, so hours-long
jobs are supported. One gate for both scheduled and immediate starts means
FR-023's checks exist in one place.

**Alternatives considered**: a cron job (coarser than the existing
scheduled-delivery pattern); starting immediate runs directly from the
approve view (two places to enforce the run-time checks and limits).

---

## R8. Resuming without duplicates (FR-062)

**Decision**:

- Progress (phase, counts, last completed write batch) is stored on the
  import row.
- The working directory lives under `IMPORT_TMPFILE_DIRECTORY` in a
  per-import directory and is kept while a failed import is resumable. If it
  is missing on resume (different host, cleaned disk), the archive is fetched
  and converted again.
- Every object a run creates or attaches is recorded in a provenance table
  (R9) **in the same transaction** as the write, with a source key that does
  not depend on converter-assigned IDs: source user ID, source channel ID, the
  conversation key, and for messages a digest of (conversation, sender, sent
  time, content, occurrence index). Resume skips anything whose key is already
  recorded.
- Messages are written in batches (default 5,000), one transaction per batch
  covering messages, per-user message rows, reactions, attachment links and
  provenance rows.
- Accounts, channels, subscriptions and role changes are applied before
  messages, each idempotent (get-or-create by provenance key; role and
  subscription changes re-read current state).

An interrupted run therefore leaves complete accounts, channels and whole
batches of messages; nothing is half-written.

**Alternatives considered**: one transaction for the whole run (hours-long
transaction, blocks the organization, contrary to FR-063); checkpoint by
converted file index only (duplicates if the working directory is lost).

---

## R9. Provenance and audit (FR-048, FR-065, FR-066)

**Decision**:

- A new table records, per import, each message, upload, account, channel,
  subscription and role change it made, with the source key from R8. No
  column is added to `Message`, and nothing is shown in the UI. This is
  per-message data in a separate table, which departs from PRD §8.1 as spec
  decision 7 anticipated.
- New `AuditLogEventType` values for the import lifecycle (created,
  submitted, approved, declined, started, completed, failed, cancelled,
  returned to setup), with `acting_user` set to the person who acted and
  `extra_data` carrying the import ID and summary counts, never secrets.
- Changes made by a run go through the standard actions
  (`do_change_user_role`, `bulk_add_subscriptions`, channel and user
  creation), so they produce the usual audit rows and client events, with
  `acting_user` set to the import's creator. The provenance row ties each to
  the import, which records creator and approver.
- Administrators reach the record through a management command
  (`history_import_report`) that lists or exports what an import added; a
  later rollback tool can be built on the same table. No new admin UI in this
  version.

**Alternatives considered**: a nullable `history_import` column on
`Message` (touches Zulip's largest table and its indexes; contrary to the
PRD); `acting_user=None` (anonymous system changes, which FR-066 rules out).

---

## R10. People: matching, creation, roles (FR-028 to FR-035)

**Decision**:

- Match on `delivery_email` case-insensitively within the realm, excluding
  bots and system bots. A matched account is never modified except for a role
  raise listed in the approved plan and only if it is active.
- New accounts are created through the same core as `do_create_user` so
  audit rows, events and licence accounting are correct, but **without** its
  onboarding side effects: `do_create_user` posts to the new-user
  announcements channel, sends Welcome Bot messages and enqueues welcome
  emails (`process_new_human_user`, `enqueue_welcome_emails`). A prep commit
  factors the core so History Import can create a user, active or
  deactivated, with an unusable password and none of those. Default-channel
  subscriptions are not added; subscriptions come only from the plan.
- New accounts are ordinary accounts, not mirror dummies (which can be
  claimed during signup) and not `is_imported_stub`.
- Deactivated when: deactivated or deleted in the source; duplicate or
  missing email (placeholder address, as the converters do today); or
  `email_allowed_for_realm` rejects the address (FR-033).
- Licences: `check_spare_licenses_available` (from `corporate`, when billing
  is enabled) is evaluated for the count of new active accounts at preview,
  at submit, and again before the run writes anything.
- Role mapping is a table in `zerver/lib/history_import/` built from the
  converters' existing owner, admin and guest flags; Mattermost `team_admin`
  to Moderator and Teams roles are added there. The resulting role is
  `max(current, mapped)` by privilege.

**Unverified**: that every sign-in path proves control of the email address
for an active account with an unusable password (FR-032, Story 4 scenario
5). The implementation must test password reset and each enabled
authentication backend against such an account.

---

## R11. Channels, subscriptions, direct messages, visibility

**Decision**:

- Channel match is case-insensitive on name against non-archived channels.
  Public-into-public merges are automatic. Any other match is a conflict that
  must be resolved (FR-039). New channels are created with
  `create_stream_if_needed`; merged channels are not modified.
- Subscriptions are added with `bulk_add_subscriptions`. The "you were
  subscribed" Notification Bot message is sent by the subscribe view, not by
  that action, so calling the action directly sends none (FR-042); a test
  pins this.
- Direct messages use `get_or_create_direct_message_group` for the mapped
  participants, so an existing conversation is reused (FR-044). Conversations
  that include a participant who maps to no account are not possible, since
  every person maps to an account.
- Per-user message rows are created only where Zulip needs them for
  access: for direct-message participants, and for mapped source members in
  private channels with protected history. Flags are `read` (plus
  `is_private`, `starred` where the converter provides it). The converters'
  `mentioned` and wildcard-mention flags are dropped, which is what keeps
  imported messages out of *Mentions* and unread counts (FR-046). No message
  events, emails or push notifications are generated because the send path is
  not used. `edit_history` is not written.
- Content is rendered with the standard Markdown renderer for the mapped
  sender and realm (FR-050).

**Consequence to confirm**: in an existing private channel with protected
history, existing subscribers who were not members of the source channel will
not see the imported messages, consistent with how protected history works.

---

## R12. Message retention policies

**Finding**: Organization and channel retention policies delete messages by
`date_sent`. Imported messages older than the policy would be removed by the
next retention run.

**Decision**: The preview warns, per channel and for direct messages, when a
retention policy would remove imported messages, with an approximate count.
The import does not change retention settings or exclude anything
automatically.

**Status**: Not covered by the spec. See open item 4.

---

## R13. Files (FR-051, FR-057)

**Decision**: File downloads are their own phase after conversion, using the
deferred requests from R1, eight in parallel, three retries, 120 seconds per
file (defaults in settings). Each file is checked against
`MAX_FILE_UPLOAD_SIZE` while streaming and against the organization's quota
(`check_upload_within_quota`) before it is stored through the normal upload
backend as an `Attachment` owned by the mapped sender, and linked to its
message so the usual access rules apply. A file that fails for any reason is
recorded (sanitized URL, reason), its message keeps the original link, and it
is listed in the completion summary. Files in excluded channels are dropped
before the phase starts.

---

## R14. Archives as untrusted input (FR-058)

**Decision**: One extractor in `zerver/lib/history_import/archive.py` is
used for all three sources. It rejects absolute paths, `..` components,
symlinks and special files; resolves every target inside the working
directory before writing; and counts bytes written against
`HISTORY_IMPORT_MAX_WORKING_SPACE_MB`, which also bounds the archive download
and downloaded files. The Slack-specific checks in `do_convert_zipfile`
(expected layout, expansion ratio) continue to apply. Exceeding the bound
fails the import before anything is written to the organization.

Only zip archives are accepted (needed for R5's ranged reads; Slack and
`mmctl` exports are zips; a Teams export directory is zipped by the
customer).

---

## R15. Permission, availability and API surface

**Decision**:

- New realm group setting `can_import_history_group`, following the existing
  group-setting pattern (`Realm.REALM_PERMISSION_GROUP_SETTINGS`, three-step
  migration, `realm_can_import_history_group` in `/register` and realm update
  events, settings UI). Default Administrators; `allow_everyone_group=False`
  and `allow_internet_group=False` so guests and "everyone including guests"
  cannot be chosen; added to the owner-only list in `update_realm`.
- Server setting `HISTORY_IMPORT_ENABLED` (default `False`; Zulip Cloud sets
  it to `True`). During the design-partner phase,
  `HISTORY_IMPORT_REALM_ALLOWLIST` (default `None`, meaning all
  organizations) restricts it to named subdomains; it is removed after
  general availability and needs no migration.
- One access function decides, per request, whether the user may view,
  modify, approve or cancel a given import; every view and the tus upload
  hook call it. Imports are always looked up by `(realm, id)`.
- Uploads reuse the tus flow in `zerver/views/tusd.py` and
  `MAX_WEB_DATA_IMPORT_SIZE_MB`. If that limit is `0`, only archive links are
  offered.
- REST endpoints under `/json/history_imports`, documented in
  `zerver/openapi/zulip.yaml` with a feature-level bump and changelog entry,
  as the data-export endpoints are. See
  [contracts/rest-api.md](./contracts/rest-api.md).
- Approval submits the plan digest the owner was shown; the server refuses
  if it is not the current one.

---

## R16. Version targeting

**Finding**: The spec targets "Zulip Server 13.0". This checkout is
`14.0-dev` and `LATEST_RELEASE_VERSION` is 13.3, so 13.0 has shipped.

**Decision**: Plan against `main` (first released in 14.0). API documentation
says "New in Zulip 14.0 (feature level N)". See open item 5.

---

## Open items for the PM and engineering lead

None of these block writing tasks, but each is a decision this plan made
without confirmation.

1. **Ordering (R2)**: FR-045's requirement that imported messages interleave
   by sent time with existing messages in the same conversation is not
   achievable in this feature. The plan appends them and tells the approver
   how many conversations are affected. Accept, or scope a message-ordering
   project separately.
2. **Private channels with protected history (R11)**: existing subscribers
   who were not in the source channel will not see imported messages there.
3. **Unlisted changes at run time (R4)**: the plan returns the whole import
   for re-preview rather than skipping single changes.
4. **Retention policies (R12)**: warn only; imported old messages may be
   removed by an existing policy.
5. **Release target (R16)**: 14.0, not 13.0.
6. **Sign-in for new accounts (R10)**: needs verification per authentication
   backend before launch.
7. **Per-message provenance table (R9)**: departs from PRD §8.1.
8. The spec's own unconfirmed deviations (its "Decisions that differ from the
   PRD", and the two unverified facts about partners' file hosts) still
   stand; this plan builds on them as written.
