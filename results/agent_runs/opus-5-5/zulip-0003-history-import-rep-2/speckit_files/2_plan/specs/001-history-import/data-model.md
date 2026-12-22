# Data Model: History Import into an Existing Organization

**Feature**: `001-history-import` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All new models go in a new module, `zerver/models/history_imports.py`, and
are re-exported from `zerver/models/__init__.py`, like
`zerver/models/realms.py:RealmExport`. Schema changes need migrations in
`zerver/migrations/` (next number after
`0818_usersetting_web_right_click_opens_message_actions_menu`). See
[plan.md](./plan.md) "Migrations" for the order.

Research decisions are referred to as R1–R23 ([research.md](./research.md)).

---

## Changes to existing models

### `Realm` (`zerver/models/realms.py`)

| Field | Type | Notes |
|-------|------|-------|
| `can_import_history_group` | `ForeignKey(UserGroup, on_delete=RESTRICT, related_name="+")` | FR-001. Added to `REALM_PERMISSION_GROUP_SETTINGS` with `allow_nobody_group=True`, `allow_everyone_group=False`, `default_group_name=SystemGroups.ADMINISTRATORS`. Only owners can change it (R14). |

### `AuditLogEventType` (`zerver/models/realm_audit_logs.py`)

New values 1001–1010 (`HISTORY_IMPORT_*`, R13). Existing `USER_CREATED`,
`USER_ROLE_CHANGED`, `SUBSCRIPTION_CREATED` and `CHANNEL_CREATED` entries
written by a run have `extra_data["history_import_id"]`.

### No changes to `Message`, `UserMessage`, `Stream`, `UserProfile`, `Attachment`

Imported rows are ordinary rows (FR-028, spec entity "Imported message and
imported file"). They can be traced through the mapping tables below.

---

## `HistoryImport`

One import attempt for one organization (spec entity "History import").

| Field | Type | Notes |
|-------|------|-------|
| `id` | `AutoField` | |
| `realm` | `ForeignKey(Realm, CASCADE)` | |
| `source` | `PositiveSmallIntegerField` (choices) | `SLACK=1`, `MATTERMOST=2`, `MICROSOFT_TEAMS=3`. Exposed in the API as `"slack"`, `"mattermost"`, `"microsoft_teams"`. |
| `status` | `PositiveSmallIntegerField` (choices) | See the state machine below. Indexed with `realm`. |
| `archive_kind` | `PositiveSmallIntegerField` | `UPLOAD=1`, `LINK=2`. |
| `archive_url` | `TextField(null=True)` | Link mode only. Must be https. Shown to people who can manage the import, never in DMs. Set to null at a final status. |
| `archive_upload_path_id` | `TextField(null=True)` | Upload mode only (R12). The file is deleted at a final status. |
| `archive_size` | `BigIntegerField(null=True)` | From `Content-Range`/upload. |
| `archive_fingerprint` | `CharField(max_length=64, null=True)` | SHA-256 hex of the central directory (R4). Set when the preview succeeds. |
| `encrypted_credentials` | `BinaryField(null=True)` | SecretBox ciphertext (R6). Never serialized. Set to null at a final status. |
| `source_workspace_id` | `TextField(null=True)` | For the duplicate warning (R19). |
| `excluded_source_channel_ids` | `JSONField(default=list)` | List of source channel keys. Frozen after submission (FR-017, R16). |
| `preview` | `JSONField(null=True)` | See "Preview document" below. |
| `failure_reason` | `TextField(null=True)` | A machine code plus readable text, for example `"archive_changed"`. |
| `progress` | `JSONField(default=dict)` | `{"phase": "...", "counts": {...}, "writing": {"step": "...", "last_batch": N}}` (FR-034, R8). |
| `summary` | `JSONField(null=True)` | Completion counts (FR-035). |
| `created_by` | `ForeignKey(UserProfile, SET_NULL, null=True)` | The import manager. |
| `date_created` | `DateTimeField` | |
| `submitted_at` | `DateTimeField(null=True)` | Upper limit for message timestamps (R17). |
| `submitted_by_owner` | `BooleanField(default=False)` | True if the creator was an owner at submission. |
| `approved_by` | `ForeignKey(UserProfile, SET_NULL, null=True)` | FR-013. Set to the creator when an owner submits. |
| `approved_at` | `DateTimeField(null=True)` | |
| `declined_by` / `cancelled_by` | `ForeignKey(UserProfile, SET_NULL, null=True)` | |
| `scheduled_start` | `DateTimeField(null=True)` | Stored in UTC. `null` means "start as soon as approved" (FR-014). |
| `started_at` / `ended_at` | `DateTimeField(null=True)` | `ended_at` is the "completion time". |
| `last_progress_at` | `DateTimeField(null=True)` | Heartbeat used to detect stuck runs (R8). |

**Constraints and indexes**

- Partial unique index: at most one row per `realm` with
  `status IN (queued, running)`. This is a database backstop for the
  per-organization limit (FR-037). The server-wide limit of 2 is enforced
  by the scheduler (R7).
- Index on `(status, scheduled_start)` for the scheduler query.

**Validation rules**

- `archive_url`: `https` scheme only, length ≤ 2048, no userinfo. The link
  is checked again after each redirect (R5).
- `source = SLACK` requires a bot token with `SLACK_IMPORT_TOKEN_SCOPES`.
  `MICROSOFT_TEAMS` requires a Graph token. `MATTERMOST` takes no
  credentials (FR-004).
- An upload's size must be ≤ `MAX_WEB_DATA_IMPORT_SIZE_MB` (FR-005).
- `scheduled_start`, if given, must not be more than 1 year in the future.
  A time in the past is allowed and means "as soon as approved" (edge
  case).
- Excluded channel keys must be source channel keys present in `preview`.

### State machine

The spec's status list is refined with three internal states:
`preview_ready` (the preview has been built but not submitted),
`queued` (picked by the scheduler but not yet running) and
`preview_failed`. The API reports all of them. The UI shows `queued` as
"Starting" and `preview_failed` as "Preview failed".

```text
             create
               │
               ▼
            setup ──(archive provided, credentials valid)──▶ previewing
                                                       │            │
                                            preview ok │            │ preview error
                                                       ▼            ▼
                                               preview_ready   preview_failed
                                                       │            │ (update link / re-upload → previewing)
                     submit by owner ┌─────────────────┤ submit by non-owner
                                     ▼                 ▼
                                 approved ◀─approve─ awaiting_approval ─decline─▶ declined*
                                     │                 │
       update link, different archive│                 │ update link, different archive
                ┌────────────────────┴─────────────────┘
                ▼
           previewing  (approval cleared; must be submitted again)
                                     │
               scheduler: start time reached, slots free
                                     ▼
                                  queued ──▶ running ──▶ completed*
                                     │          │
                                     │          └──────▶ failed*
                                     ▼
   start-time checks fail (R15) ──▶ failed* / cancelled* (creator lost permission)

   cancel: from setup, previewing, preview_ready, preview_failed, awaiting_approval,
           approved (owner only after approval; see FR-033) ──▶ cancelled*
```

`*` = final status. Entering a final status, in the same transaction,
always:

1. sets `encrypted_credentials` and `archive_url` to null (FR-007);
2. schedules deletion of the uploaded archive and the working directory;
3. sets `ended_at`;
4. writes the audit log entry (FR-036);
5. sends the `history_import` update event.

All of this happens in one helper, `do_set_history_import_status`.

**What can be changed in each status**

| Change | Allowed statuses |
|--------|-----------------|
| Excluded channels | `preview_ready` (FR-017: not after submission) |
| Schedule | `preview_ready`, `awaiting_approval`, `approved` (approval kept, FR-015) |
| Update link / re-upload | `setup`, `preview_failed`, `preview_ready`, `awaiting_approval`, `approved` (FR-016, R4) |
| Approve / decline | `awaiting_approval` |
| Anything | Refused in `queued`, `running` and final statuses (US7 scenario 4) |

---

## Preview document (`HistoryImport.preview`)

This is a JSON object built by `zerver/lib/history_import/preview.py`. It
is the payload returned by the API (see
[contracts/rest-api.md](./contracts/rest-api.md#preview-object)), and it's
summarized in the approval DM. It covers FR-009 and the warnings decided
in R1, R10, R11 and R19.

```text
preview
├── built_at                       timestamp
├── fingerprint                    string (copy of archive_fingerprint)
├── date_range                     {first: ts, last: ts}
├── estimated_message_count        int
├── file_count                     int
├── channels[]                     one per source channel
│   ├── source_channel_id          string (key used for exclusion)
│   ├── source_name, is_private
│   ├── action                     "create" | "merge"
│   ├── target_stream_id           int | null (merge)
│   ├── target_name                string (existing name, or the new non-clashing name)
│   ├── not_merged_reason          null | "private_source_public_target"
│   │                                   | "cannot_administer_private_target" | "archived_name_clash"
│   ├── new_subscriber_count       int
│   ├── guests_not_subscribed[]    user ids (R11)
│   └── estimated_message_count    int
├── people
│   ├── matched_count, new_count, new_deactivated_count
│   ├── new_by_role                {"administrator": n, "moderator": n, "member": n, "guest": n}
│   └── role_raises[]              {user_id, full_name, current_role, resulting_role}
├── existing_conversations_with_earlier_messages   int (R1)
├── seat_limit                     null | {available: n, needed: n}   (R10)
└── warnings[]                     "previous_import_from_same_workspace" | "seat_limit_exceeded" | ...
```

---

## `HistoryImportUser`

Maps one source person to a Zulip account (spec entity "Person mapping").

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | `ForeignKey(HistoryImport, CASCADE)` | |
| `source_user_key` | `TextField` | Source user ID. Unique with `history_import`. |
| `user_profile` | `ForeignKey(UserProfile, CASCADE)` | |
| `action` | `PositiveSmallIntegerField` | `MATCHED=1`, `CREATED=2`. |
| `role_before` / `role_after` | `PositiveSmallIntegerField(null=True)` | Set only for matched accounts whose role was raised. |

**Rules** (FR-019 to FR-021, R10):

- Match on `delivery_email__iexact`. People with no email, and mirror
  dummies, always get `CREATED`, deactivated.
- `role_after = min(role_before, cap(mapped_role))`, where `cap` never
  returns `ROLE_REALM_OWNER`.
- When the action is `MATCHED`, `is_active`, `full_name`, `avatar_*`,
  `timezone` and settings are never written.

## `HistoryImportChannel`

Maps one source channel to a Zulip channel (spec entity "Channel mapping").

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | `ForeignKey(HistoryImport, CASCADE)` | |
| `source_channel_key` | `TextField` | Unique with `history_import`. |
| `stream` | `ForeignKey(Stream, CASCADE)` | |
| `action` | `PositiveSmallIntegerField` | `MERGED=1`, `CREATED=2`. |
| `subscribed_count` | `IntegerField` | |

**Rules**: the merge conditions are in FR-023 and R11. The plan computed
at preview time is **recomputed at run start**. If a merge target changed
(for example, it was archived, or it became private and the creator can't
administer it), the run uses the new plan and records the difference in
`summary`. Because the result can only switch from "merge" to "create
under a new name", privacy can't get weaker.

## `HistoryImportMessage`

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | `ForeignKey(HistoryImport, CASCADE)` | |
| `source_message_key` | `TextField` | Converter's stable source ID (for example, the Slack channel ID plus `ts`). Unique with `history_import`. |
| `message` | `ForeignKey(Message, CASCADE)` | |

This is used for idempotent resume (R8) and traceability (FR-030). It's
written in the same transaction as the message batch.

## `HistoryImportFileFailure`

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | `ForeignKey(HistoryImport, CASCADE)` | |
| `message` | `ForeignKey(Message, SET_NULL, null=True)` | |
| `url` | `TextField` | Original URL, kept in the message (FR-031). |
| `reason` | `TextField` | For example `"blocked_by_outgoing_proxy"`, `"http_503_after_retries"`, `"too_large"`. |

---

## Summary document (`HistoryImport.summary`)

FR-035:

```text
summary
├── channels_created, channels_merged
├── accounts_created, accounts_matched
├── roles_raised[]               {user_id, from, to}
├── messages_imported, files_imported
├── files_failed_count           (details in HistoryImportFileFailure)
└── merge_plan_changes[]         channels whose plan changed between preview and run
```

## Relationships

```text
Realm 1───* HistoryImport 1───* HistoryImportUser    *───1 UserProfile
                          1───* HistoryImportChannel *───1 Stream
                          1───* HistoryImportMessage *───1 Message
                          1───* HistoryImportFileFailure
                          *───1 UserProfile (created_by / approved_by / declined_by / cancelled_by)
Realm *───1 UserGroup (can_import_history_group)
```
