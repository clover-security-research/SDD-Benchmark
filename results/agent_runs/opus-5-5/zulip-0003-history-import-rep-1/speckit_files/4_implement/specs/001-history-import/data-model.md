# Data Model: History Import into an Existing Organization

**Feature**: `001-history-import` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Only one new table is added. Imported messages, uploads, users and channels are
ordinary Zulip rows with nothing that marks them as imported (spec, Key
Entities). The preview, mappings and summary are bounded-size JSON documents on
the import row. They scale with the number of people and channels, not
messages.

---

## 1. `HistoryImport` (new model, `zerver/models/history_imports.py`)

Exported from `zerver/models/__init__.py`. Table `zerver_historyimport`.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `AutoField` | Import ID shown in UI, API and audit log. |
| `realm` | `FK Realm`, `CASCADE` | Indexed with `status`. |
| `created_by` | `FK UserProfile`, `SET_NULL`, nullable | Import manager. Kept if they lose permission or are deactivated (Edge case). |
| `source` | `PositiveSmallIntegerField`, choices `SLACK=1`, `MATTERMOST=2`, `MICROSOFT_TEAMS=3` | |
| `status` | `PositiveSmallIntegerField`, choices (see §2) | Indexed. |
| `failure_reason` | `PositiveSmallIntegerField`, nullable, choices (see §2.3) | Stable machine code. Text is rendered by the client/notifications. |
| `failure_details` | `TextField`, default `""` | Safe, user-facing detail (e.g. HTTP status). Never contains credentials or URLs with query strings. |
| `archive_url` | `TextField`, nullable | `https` only. Pre-signed query strings are secrets: returned to the API only as `archive_url_host` + `archive_url_redacted` (path without query). Cleared at terminal states. |
| `archive_path_id` | `TextField`, nullable | Upload-backend path of an uploaded archive (`history-import/<realm_id>/<random>/archive.zip`). File deleted and field cleared at terminal states. Exactly one of `archive_url` / `archive_path_id` is set before a terminal state. |
| `archive_filename` | `TextField`, default `""` | Display only. |
| `archive_size` | `BigIntegerField`, nullable | Bytes. Part of the fingerprint. |
| `archive_fingerprint` | `CharField(64)`, nullable | Hex SHA-256 of the central-directory bytes (research R4). Set by the preview. |
| `encrypted_credentials` | `BinaryField`, nullable | AES-GCM `nonce ‖ ciphertext`. Associated data `f"{realm_id}:{id}"` (research R8). Never serialized. Set to `NULL` at terminal states. |
| `excluded_source_channel_ids` | `JSONField(list[str])`, default `[]` | Source channel keys from the preview. |
| `preview` | `JSONField`, nullable | See §3. |
| `person_mapping` | `JSONField`, default `{}` | See §4. Filled by the preview, then completed with Zulip IDs during the run. |
| `channel_mapping` | `JSONField`, default `{}` | See §5. |
| `start_as_soon_as_approved` | `BooleanField`, default `True` | |
| `scheduled_start_time` | `DateTimeField`, nullable | Required when `start_as_soon_as_approved` is false. Must be in the future when set. |
| `date_created` | `DateTimeField`, default `now` | |
| `date_submitted` | `DateTimeField`, nullable | |
| `submitted_by` | `FK UserProfile`, `SET_NULL`, nullable | |
| `approved_by` | `FK UserProfile`, `SET_NULL`, nullable | Owner who approved, or the submitting owner (auto-approval). |
| `date_approved` | `DateTimeField`, nullable | |
| `declined_by` | `FK UserProfile`, `SET_NULL`, nullable | |
| `cancelled_by` | `FK UserProfile`, `SET_NULL`, nullable | |
| `date_started` | `DateTimeField`, nullable | Set when the scheduler claims the import. |
| `date_ended` | `DateTimeField`, nullable | Completed, failed, cancelled or declined. |
| `last_heartbeat` | `DateTimeField`, nullable | Updated by the worker at least every 5 minutes while running. |
| `progress` | `JSONField`, default `{}` | See §6. |
| `summary` | `JSONField`, nullable | See §7. Set at completion or failure. |
| `working_directory` | `TextField`, nullable | Absolute path under `IMPORT_TMPFILE_DIRECTORY`. Kept for resume (research R10). |
| `resumable_until` | `DateTimeField`, nullable | Set when a run fails during the writing phase. |

**Indexes**: `(realm, status)`, `(status, scheduled_start_time)` (scheduler
query), `(realm, -date_created)` (listing).

**Constraints**:
- `CheckConstraint`: not both `archive_url` and `archive_path_id`.
- `CheckConstraint`: `start_as_soon_as_approved OR scheduled_start_time IS NOT NULL`.

**Relationships**: Many imports per realm. Imports don't reference messages,
streams or users they created (FR-030). The audit log links them (§8).

---

## 2. Status, phases and failure reasons

### 2.1 Status state machine (`HistoryImport.Status`)

| Value | Name | API string | Meaning |
|-------|------|-----------|---------|
| 1 | `PREVIEWING` | `previewing` | Preview being built by the worker. Spec "setup/previewing". |
| 2 | `PREVIEW_READY` | `ready` | Preview built. Exclusions, schedule and link are editable before submitting. Spec "setup". |
| 3 | `AWAITING_APPROVAL` | `awaiting_approval` | Submitted by a non-owner. |
| 4 | `APPROVED` | `approved` | Waiting for its start time / a free run slot. |
| 5 | `RUNNING` | `running` | Claimed by the scheduler. |
| 6 | `COMPLETED` | `completed` | Terminal. |
| 7 | `FAILED` | `failed` | Terminal, except Resume (research R10). Includes preview failures. |
| 8 | `CANCELLED` | `cancelled` | Terminal. |
| 9 | `DECLINED` | `declined` | Terminal. |

```text
           create
             │
             ▼
        PREVIEWING ──(preview error)──────────────────────────► FAILED
             │ preview ok
             ▼
      ┌─ PREVIEW_READY ◄──────────────────────┐
      │      │ submit (non-owner)             │
      │      ▼                                │
      │  AWAITING_APPROVAL ──decline──► DECLINED
      │      │ approve (owner)                │
      │      ▼                                │
      └► APPROVED ◄── submit (owner: auto-approved)
             │ scheduler: due & slot free (≤2 RUNNING)
             ▼
          RUNNING ──error──► FAILED ──resume (writing phase only,
             │                  ▲        before resumable_until)──► RUNNING
             ▼                  │
         COMPLETED     heartbeat stale > 30 min

 cancel: PREVIEWING / PREVIEW_READY / AWAITING_APPROVAL / APPROVED ──► CANCELLED
```

**Transition rules** (enforced in `zerver/actions/history_imports.py`, each in
`transaction.atomic` with `select_for_update` on the row):

| Action | From | Who | Effect |
|--------|------|-----|--------|
| create | — | import manager or owner (FR-002) | `PREVIEWING`. Enqueue `build_preview`. Audit `HISTORY_IMPORT_CREATED`. |
| edit (exclusions, schedule, link) | `PREVIEW_READY`, `AWAITING_APPROVAL`, `APPROVED` | creator or owner (FR-003, FR-015) | Exclusions can only change before submit (`PREVIEW_READY`). Schedule and link can change until `RUNNING`, and approval is kept. A link change requires an equal fingerprint (R4), otherwise it's rejected. |
| submit | `PREVIEW_READY` | creator or owner | Non-owner: `AWAITING_APPROVAL`, DM every active owner. Owner: `APPROVED`, `approved_by=self`. Audit `HISTORY_IMPORT_SUBMITTED` (+ `APPROVED`). |
| approve | `AWAITING_APPROVAL` | owner (FR-004) | `APPROVED`, `approved_by`, `date_approved`. Audit. DM the creator. |
| decline | `AWAITING_APPROVAL` | owner | `DECLINED`. Purge credentials and archive (FR-009). Audit. DM the creator. |
| cancel | `PREVIEWING`, `PREVIEW_READY`, `AWAITING_APPROVAL` | creator or owner | `CANCELLED`, purge. Audit. |
| cancel | `APPROVED` | owner only (FR-003) | same |
| cancel / edit | `RUNNING` and terminal states | anyone | **Rejected** (US3-AS7). |
| start | `APPROVED` | system (scheduler) | `RUNNING`, `date_started`. Audit `HISTORY_IMPORT_STARTED`. |
| complete | `RUNNING` | system | `COMPLETED`, `summary`, purge, delete the working directory. Audit. DM the creator and owners. |
| fail | `PREVIEWING`, `RUNNING` | system | `FAILED`, `failure_reason`, partial `summary`, purge credentials and uploaded archive. Keep the working directory only if the phase was `writing`. Audit. DM the creator and owners (run) or creator (preview). |
| resume | `FAILED` with `resumable_until > now` | creator or owner | `RUNNING` (writing phase only). Audit `HISTORY_IMPORT_STARTED` with `{"resumed": true}`. |

"Purge" = set `encrypted_credentials = NULL` and `archive_url = NULL`, and delete
the stored file and clear `archive_path_id`.

### 2.2 Run phases (`progress["phase"]`)

`downloading_archive` → `converting` → `downloading_files` → `writing`
(matches FR-039). `converting` and `downloading_files` interleave inside the
converters. The phase reported is the converter's current step.

### 2.3 Failure reasons (`HistoryImport.FailureReason`)

`ARCHIVE_UNREADABLE`, `ARCHIVE_WRONG_SOURCE`, `ARCHIVE_UNSAFE` (traversal,
symlink, size/ratio), `ARCHIVE_LINK_INVALID` (expired/4xx at start, US5-AS3),
`ARCHIVE_LINK_NO_RANGE_SUPPORT`, `ARCHIVE_CHANGED` (fingerprint mismatch at
start), `ARCHIVE_HOST_BLOCKED`, `CREDENTIALS_INVALID`, `WORKER_STALLED`,
`INTERNAL_ERROR`.

---

## 3. Preview (`HistoryImport.preview` JSON)

```json
{
  "source_workspace": {"id": "T0123", "name": "Acme"},
  "channels_to_create": [{"source_id": "C1", "name": "announcements", "invite_only": false}],
  "channel_merges": [
    {"source_ids": ["C2", "C9"], "source_names": ["design", "Design"],
     "zulip_stream_id": 17, "invite_only": false, "is_archived": false,
     "topics_with_existing_messages": 0}
  ],
  "people_matched": 41,
  "people_created": 12,
  "people_created_active": 10,
  "placeholders_created": 3,
  "role_increases": [{"user_id": 8, "current_role": 400, "new_role": 200}],
  "estimated_message_count": 1043000,
  "estimated_file_count": 52000,
  "date_range": {"start": "2019-04-02", "end": "2026-11-30"},
  "dm_conversations_with_existing_messages": 37,
  "warnings": [
    {"type": "email_collision", "email": "ana@example.com", "source_ids": ["U1", "U7"]},
    {"type": "email_not_allowed", "count": 4},
    {"type": "seat_limit", "new_active_accounts": 10, "available_licenses": 6},
    {"type": "previous_import", "history_import_id": 3},
    {"type": "renamed_channel", "source_name": "a/b", "zulip_name": "a-b"}
  ]
}
```

- `channel_merges[*].zulip_stream_id` is replaced by `null` and
  `invite_only: true` in API responses for users who can't access that private
  channel's metadata (Edge case). Clients render "an existing private channel".
- `role_increases` lists every matched account whose role increases (US4-AS6),
  including moderator and member increases. Owner/admin increases are
  highlighted by the client.
- `seat_limit` is only computed when `corporate` billing is enabled for the realm.

**Validation**: the preview is recomputed only when the import is created. It's
immutable once submitted. Excluding channels doesn't change it. The client
derives the "after exclusions" counts from `excluded_source_channel_ids`.

---

## 4. Person mapping (`HistoryImport.person_mapping` JSON)

Keyed by source user ID:

```json
{
  "U1": {"email": "ana@example.com", "match": "matched", "user_id": 8,
          "source_role": "workspace_admin", "mapped_role": 200,
          "resulting_role": 200, "source_active": true, "resulting_active": true},
  "U2": {"email": "new@example.com", "match": "created", "user_id": null,
          "source_role": "member", "mapped_role": 400, "resulting_role": 400,
          "source_active": false, "resulting_active": false},
  "B3": {"email": null, "match": "placeholder", "user_id": null, ...}
}
```

- `match ∈ {matched, created, placeholder}`.
- `user_id` is filled at preview time for matches and during the run for
  created/placeholder accounts. That's what makes user creation idempotent on
  resume.
- **Invariants** (FR-020/FR-021, SC-007): for `matched`,
  `resulting_role = more_privileged(current_role, mapped_role)` and
  `resulting_active = current is_active`.

## 5. Channel mapping (`HistoryImport.channel_mapping` JSON)

Keyed by source channel ID:

```json
{"C1": {"source_name": "announcements", "zulip_name": "announcements",
        "action": "create", "stream_id": null, "invite_only": false},
 "C2": {"source_name": "design", "action": "merge", "stream_id": 17},
 "C5": {"source_name": "random", "action": "exclude"}}
```

`action ∈ {create, merge, exclude}`. `exclude` is derived from
`excluded_source_channel_ids` at submission. `stream_id` is filled when created.

## 6. Progress (`HistoryImport.progress` JSON)

```json
{"phase": "writing",
 "counts": {"archive_bytes_downloaded": 0, "archive_bytes_total": 0,
            "files_downloaded": 51023, "files_failed": 12, "files_total": 52000,
            "messages_written": 640000, "messages_total": 1043000},
 "last_committed_batch": 639,
 "users_done": true, "channels_done": true, "subscriptions_done": true, "emoji_done": true}
```

## 7. Completion summary (`HistoryImport.summary` JSON)

```json
{"channels_created": 18, "channels_merged": 4,
 "accounts_created": 12, "accounts_matched": 41, "placeholders_created": 3,
 "role_increases": 2,
 "messages_imported": 1042876, "files_imported": 51988,
 "failed_files": [{"url_host": "files.example.internal", "url_path": "/a/b.pdf",
                   "message_id": 912345, "reason": "blocked_host"}],
 "failed_files_truncated": false,
 "not_subscribed_to_private_channels": [{"stream_id": 17, "user_ids": [8, 22]}],
 "phase_reached": "writing", "batches_committed": 1043}
```

`failed_files` is capped at 10,000 entries (`failed_files_truncated`). URLs are
stored without query strings, which may contain signatures.

## 8. Audit log (`RealmAuditLog`, `zerver/models/realm_audit_logs.py`)

New `AuditLogEventType` members in an unused numeric block (verify at
implementation time):
`HISTORY_IMPORT_CREATED`, `HISTORY_IMPORT_SUBMITTED`, `HISTORY_IMPORT_APPROVED`,
`HISTORY_IMPORT_DECLINED`, `HISTORY_IMPORT_STARTED`, `HISTORY_IMPORT_COMPLETED`,
`HISTORY_IMPORT_FAILED`, `HISTORY_IMPORT_CANCELLED`.

- `acting_user` = the human for create/submit/approve/decline/cancel/resume, and
  `None` for system transitions (FR-041).
- `extra_data = {"history_import_id": id, "summary_counts": {...}}`.
- `USER_CREATED`, `USER_DEACTIVATED`, `USER_ROLE_CHANGED` and
  `SUBSCRIPTION_CREATED` / `CHANNEL_CREATED` entries made by a run have
  `acting_user=None` and `extra_data["history_import_id"]`.
- New realm setting change: `REALM_PROPERTY_CHANGED` entries for
  `can_import_history_group` use the existing group-setting audit format.

## 9. Realm setting

`Realm.can_import_history_group` — `ForeignKey("UserGroup", on_delete=RESTRICT,
related_name="+")`. Registered in `Realm.REALM_PERMISSION_GROUP_SETTINGS` with
`GroupPermissionSetting(allow_nobody_group=True, allow_everyone_group=False,
default_group_name=SystemGroups.ADMINISTRATORS)`. Owner-only to change.

## 10. Server settings (`zproject/default_settings.py`)

| Setting | Default | Purpose |
|---------|---------|---------|
| `HISTORY_IMPORT_ENABLED` | `False` | Server gate (FR-005). |
| `HISTORY_IMPORT_ENABLED_REALMS` | `None` | Optional subdomain allowlist for rollout. |
| `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` | `2` | FR-017. |
| `HISTORY_IMPORT_MAX_UNCOMPRESSED_BYTES` | `2 * 1024**4` (2 TiB) | Unpacking limit. |
| `HISTORY_IMPORT_MAX_ARCHIVE_MEMBERS` | `5_000_000` | Unpacking limit. |
| `HISTORY_IMPORT_RESUME_RETENTION_DAYS` | `7` | Working-directory retention after a writing-phase failure. |

Secret: `history_import_credentials_key` in `zulip-secrets.conf`.
Existing settings that are reused: `MAX_WEB_DATA_IMPORT_SIZE_MB` (upload limit),
`IMPORT_TMPFILE_DIRECTORY` (working directories), `[http_proxy] allow_addresses` /
`allow_ranges` (Smokescreen allowlist).
