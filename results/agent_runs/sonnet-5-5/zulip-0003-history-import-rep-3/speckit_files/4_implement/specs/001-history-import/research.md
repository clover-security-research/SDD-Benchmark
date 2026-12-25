# Phase 0 Research: History Import

All decisions made without stakeholder input; each is reversible in review.
No `NEEDS CLARIFICATION` remains.

## R1. Chronological placement of imported messages (FR-029/FR-030)

Facts: Zulip orders every narrow, anchor, unread pointer and local echo by
`Message.id`; `date_sent` is display only. IDs come from a global
sequence shared by all realms. New rows therefore always sort after
existing ones.

**Decision**: For each run, allocate IDs in one reserved block (as
`import_realm.increment_id` does with `nextval`) covering the imported
messages **plus** the realm's existing messages with `date_sent` later than
the earliest imported message ("tail"). Assign block IDs in
`(date_sent, original id)` order and re-key tail messages to their new IDs.
Re-keying runs in batched transactions with deferred FK checks, repointing
every table found via `Message._meta.related_objects`
(`UserMessage`, `Reaction`, `SubMessage`, `Attachment.messages`,
`ArchivedMessage`-adjacent tables, edit history etc.). A test enumerates
related objects and fails when a new FK to `Message` is not covered. After
the run, connected clients get a reload (`restart`-style) event so cached
IDs are dropped.

**Rationale**: only approach that keeps ID ordering = chronology without
touching every ordering code path.

**Alternatives**: (a) append with new IDs, keep `date_sent` honest —
violates FR-029; (b) new sort key — invasive, regression risk across
narrow/unread/search; (c) allocate IDs below the realm's minimum — those
IDs are owned by other realms/ancient rows in shared databases and are not
free.

**Cost/risks** (flagged for maintainers): permalinks by message ID,
push-notification references and bot-stored IDs for the re-keyed tail
change; large tails are slow. Mitigations: preview reports the tail size;
run refuses if tail exceeds `HISTORY_IMPORT_MAX_RENUMBERED_MESSAGES`
(default 2,000,000); re-keying done oldest-tail-first in 10k-row batches
that are resumable (FR-038) and never hold long locks (FR-042). If the
imported history is entirely newer than all existing messages, tail is
empty and nothing is re-keyed.

## R2. Silent, already-read message insertion (FR-030, SC-008)

**Decision**: Insert `Message` rows directly via bulk create (not
`do_send_messages`), with `UserMessage` rows created with the `read`
flag (plus `historical` for non-recipients where applicable); no
`mentioned`/`wildcard_mentioned`/`has_alert_word` flags; no events,
no email/push enqueue, no `edit_history`. Mention markup in content is
kept as rendered by the converter. Search index (`search_tsvector`) is
populated by the existing trigger / `fts_update_log` mechanism, which a test
verifies.

**Alternatives**: `do_send_messages` with suppression flags — too many
side effects to disable reliably; `bulk_import_user_message_data` from
`import_realm` — reused for the UserMessage flag logic where possible.

## R3. People matching and roles (FR-019–FR-024)

**Decision**: Match on `UserProfile.delivery_email` lowercased
(`delivery_email__iexact`), including bots/deactivated accounts. New
accounts: `unusable password`, `is_active` per source status, no
prereg/invite email, avatar/timezone from converter output. Role =
`max(current, mapped)` using ordering Owner(100) > Admin(200 reversed)
implemented via an explicit rank table (not numeric comparison of
`UserProfile.ROLE_*`, which is inverted). Deactivated matched users are
skipped for role and subscription changes. Duplicate emails within the
export: first wins; others become a deterministic placeholder mapped as
"unknown author". People with no email get a generated
`{id}@imported.invalid`-style `delivery_email` via existing
`SlackBotEmail`/fake-email conventions and are always new.

Messages from authors absent from the user list use the converters'
existing placeholder-user behavior (documented in the help article).

## R4. Channel merge, privacy flags (FR-025/026/012/013)

**Decision**: Preview computes, per source channel, `{action: create|merge,
target_stream_id, privacy_mismatch}`. Mismatch when source is private and
target is public/web-public, or source is public and target is private
(history shared). Submission validates every mismatch has a `decision`
in `merge|exclude|rename` (rename supplies a non-colliding name,
validated with `check_stream_name`). Name collisions between source
channels ignoring case, invalid names, over-length names: truncate to
`Stream.MAX_NAME_LENGTH`, strip invalid characters, de-duplicate with
` (2)` suffix; shown in preview. Merge never changes stream settings.
Subscriptions: current source members only, active users only, via
`bulk_add_subscriptions` equivalent without notifications.

## R5. DMs, topics (FR-027/028)

DM recipients resolved to a `Recipient` through
`get_personal_recipient`/`get_or_create_direct_message_group` after the
people mapping, so existing conversations are reused. Topics follow the
converters' output unchanged.

## R6. Archive handling (FR-006/007/008, Story 6)

**Decision**: `ArchiveSource` abstracts upload (stored via existing upload
backend, subject to the upload cap) and link. For links: https only;
HEAD/ranged GET; require `Accept-Ranges` for zips, else a clear error
(`setup` fails; no silent full copy). A small `zipfile` wrapper over a
seekable `RangeRequestFile` reads the central directory and metadata files
(users, channels, `export_info`). Run phase streams the archive to local
temp storage at start ("downloading archive" phase).

**Archive fingerprint** (FR-008): the central-directory listing hash
(sorted names + sizes + CRC32s) plus `Content-Length`. A renewed link must
match the fingerprint; on mismatch the update is **rejected** (simpler and
safer than reset-and-renotify; spec allows either).

## R7. Outbound HTTP safety (FR-035, FR-034, Story 5)

`OutgoingSession` routes through Smokescreen which denies private ranges —
precisely what customers need. **Decision**: new `fetch.py` session that
does not use the proxy but enforces: https for archive links (files may be
http/https as exported), DNS resolution up front, **deny** loopback,
link-local (incl. 169.254.169.254, fd00:ec2::254), unspecified, multicast,
reserved, IPv4-mapped IPv6 of those, and any address bound to a local
interface; allow other private ranges; operator extension
`HISTORY_IMPORT_DENIED_NETWORKS`. Connect to the validated IP (pinned,
SNI/Host preserved) to defeat DNS rebinding; manual redirect following
(max 5) revalidating each hop; per-file timeout 120 s, 3 retries with
exponential backoff (FR-036). Source credentials are attached only if the
hostname is in the source allowlist (`files.slack.com`, `*.slack.com`,
Graph hosts, Mattermost has none), never on redirects to other hosts.

**Alternatives**: allow-list customer-configured hosts — rejected (spec
says "wherever the export references them"); disabling Smokescreen —
rejected (global exposure).

## R8. Credentials at rest (FR-009)

No existing symmetric-encryption helper in the repo. **Decision**: add
`credentials.py` using Fernet from `cryptography` (already a dependency)
with a key derived (HKDF) from `settings.SECRET_KEY` + realm id + import id;
stored in `HistoryImport.encrypted_credentials` (`BinaryField`, nullable).
Cleared (set NULL) on completed/failed/declined/cancelled in the same
transaction as the status change. Credentials never logged or returned by
the API.

## R9. State machine, approval, scheduling, concurrency (FR-014–018, FR-039)

Statuses: `setup`, `previewing`, `preview_failed`, `ready`, `awaiting_approval`,
`approved`, `running`, `completed`, `failed`, `cancelled`, `declined`.
Transitions only via `zerver/actions/history_import.py` functions with
`select_for_update`. Owner-started submit goes `ready → approved`. Scheduler:
approved imports with `scheduled_start <= now` are picked by the queue
worker; a `process_queue`-style management command / existing cron
(`scheduled_jobs` pattern, minute tick) enqueues due imports.
Per-realm exclusivity via a partial unique index on active statuses; the
2-per-server cap via a DB count of `running` rows checked under advisory
lock in the worker (others re-queue with delay). Re-check permissions on
every action (FR-004). Invalidating approval: link update to a mismatching
archive is rejected, so no reset path is needed.

## R10. Resume without duplication (FR-038)

Run phases are checkpointed in `HistoryImport.progress` (JSON): users,
channels, subscriptions done flags, `last_message_batch`, files cursor.
Imported rows carry an id-map persisted in `HistoryImportIdMap`-like JSON
files in the temp dir plus `HistoryImport.id_map` (source id → Zulip id)
for users/channels, and deterministic message ID assignment (R1) so a
batch rerun uses `ON CONFLICT DO NOTHING`. "Must not be applied twice":
status check under `select_for_update`.

## R11. Notifications, audit, metrics (FR-014, FR-041, FR-044)

Notification Bot DMs through `internal_send_private_message` /
`internal_send_group_direct_message` (pattern:
`send_group_direct_message_to_admins`). Approve/Decline link points to
`/#organization/history-imports/{id}` (opens the panel detail; works on mobile
browsers). Audit: new `RealmAuditLog` event types (`REALM_HISTORY_IMPORT_*`) with
`extra_data` containing import id, approver, counts. Metrics via structured
logging (phase timings, converter warnings, per-file failure URL+status) and
`analytics` can count audit-log events weekly.

## R12. Permissions and settings (FR-002/003)

`Realm.can_import_history_group` (`GroupPermissionSetting`, default
administrators, `allow_nobody_group=False`, owners-only editable per existing
`require_system_group`/owner-only patterns used by other
owner-restricted group settings), added to realm settings API/event
schema/OpenAPI. Server switch `HISTORY_IMPORT_ENABLED` in
`default_settings.py` (Cloud on; self-hosted off), plus per-realm
override via `Realm.history_import_enabled` is **not** a column: use a
`HISTORY_IMPORT_ENABLED_REALMS` setting list for design-partner rollout to
avoid a second migration column. Panel hidden and endpoints return an
error when unavailable.

Commit structure: (1) settings + group setting + migration; (2) model +
audit types; (3) fetch/archive libs; (4) matching/preview; (5) merge run
(users/channels/DMs); (6) ordering; (7) files; (8) actions/views/worker +
OpenAPI + changelog; (9) web panel; (10) help center/docs.

## Items needing maintainer sign-off

1. R1 message re-keying (permalink changes, size cap).
2. R7 bypassing Smokescreen for this feature (security review).
3. R8 key derivation from `SECRET_KEY`.
4. Migration review per `docs/subsystems/schema-migrations.md`.

### Sign-off status (recorded during implementation)

No maintainer was available during implementation, so each item above was
implemented as designed and is flagged here for review before merge:

1. R1 re-keying: implemented with `HISTORY_IMPORT_MAX_RENUMBERED_MESSAGES`
   as the cap; all foreign keys to `zerver_message` are discovered from
   model metadata rather than hard-coded.
2. R7 fetching: implemented in `zerver/lib/history_import/fetch.py` with its
   own address validation instead of the Smokescreen proxy; needs the
   security review.
3. R8 credentials: Fernet key derived with HKDF from `SECRET_KEY`, the realm
   id, and the import id.
4. Migrations `0819`-`0822` follow the add-column / default / alter pattern
   in `docs/subsystems/schema-migrations.md`; the new table is excluded from
   realm exports.
