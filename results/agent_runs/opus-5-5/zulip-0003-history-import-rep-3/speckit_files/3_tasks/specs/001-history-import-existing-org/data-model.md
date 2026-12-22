# Data Model: History Import into an Existing Organization

**Feature**: `001-history-import-existing-org` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

The feature adds **one table** (`HistoryImport`), **one realm column**
(`Realm.can_import_history_group`) and **new audit log event types**.
Imported messages, uploads, subscriptions, reactions, emoji and accounts are
ordinary rows in existing tables, with no per-message "imported" marker
(spec, Key Entities). Preview, people mapping, channel mapping, progress and
summary are stored as JSON on the `HistoryImport` row. They are bounded in
size: at most about 2,300 people and a few thousand channels per import. They
are always read and written together with the import's status.

---

## 1. `HistoryImport` (new: `zerver/models/history_imports.py`)

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | `AutoField` PK | | Used in URLs, events, audit logs and DMs. |
| `realm` | FK → `Realm`, `CASCADE` | no | Target organization. |
| `created_by` | FK → `UserProfile`, `SET_NULL` | yes | Import manager who created it. |
| `date_created` | `DateTimeField` | no | |
| `source` | `PositiveSmallIntegerField` | no | `SOURCE_SLACK=1`, `SOURCE_MATTERMOST=2`, `SOURCE_MICROSOFT_TEAMS=3`. API slugs: `slack`, `mattermost`, `microsoft_teams`. |
| `source_workspace_id` | `TextField` | yes | Slack team ID, Mattermost team name, or Teams tenant ID. Filled by the preview. Used for the duplicate-import warning. |
| `archive_type` | `PositiveSmallIntegerField` | no | `ARCHIVE_UPLOAD=1`, `ARCHIVE_URL=2`. |
| `archive_upload_path_id` | `TextField` | yes | Upload-backend path (`import/history/<realm_id>/<random>/archive.zip`). Deleted from storage on reaching a final state. |
| `archive_upload_file_name` | `TextField` | yes | Display only. |
| `encrypted_archive_url` | `BinaryField` | yes | `SecretBox(version byte + ciphertext)` of the full `https` link (FR-009). |
| `archive_url_redacted` | `TextField` | yes | `https://host/path`, with no query string or fragment. Safe for logs and the UI. |
| `archive_size_bytes` | `PositiveBigIntegerField` | yes | From the preview. |
| `archive_fingerprint` | `CharField(64)` | yes | sha256 hex (research R7). |
| `encrypted_credentials` | `BinaryField` | yes | Encrypted JSON: `{"slack_token"}` or `{"tenant_id","client_id","client_secret"}`. Null for Mattermost. **Set to null on every final state** (FR-008). |
| `status` | `PositiveSmallIntegerField`, indexed | no | See §2. |
| `failure_reason` | `TextField` | yes | Human-readable, translated when shown. Never contains secrets. |
| `failure_code` | `CharField(64)` | yes | Machine code, such as `invalid_archive`, `link_expired`, `fingerprint_mismatch`, `credentials_invalid`, `internal_error`. |
| `excluded_source_channel_ids` | `JSONField(list[str])` | no, default `[]` | Frozen once status leaves `PREVIEW_READY` (FR-013). |
| `preview` | `JSONField` | yes | Shape in §3.1. |
| `person_mappings` | `JSONField` | yes | Shape in §3.2. Recomputed at run start. Stored before writing begins, for resumability. |
| `channel_mappings` | `JSONField` | yes | Shape in §3.3. Same lifecycle as `person_mappings`. |
| `start_mode` | `PositiveSmallIntegerField` | yes | `START_WHEN_APPROVED=1`, `START_AT_TIME=2`. Set at submit. |
| `scheduled_start_time` | `DateTimeField`, indexed | yes | Required when `start_mode=START_AT_TIME`. |
| `submitted_by` / `date_submitted` | FK `SET_NULL` / `DateTimeField` | yes | |
| `approved_by` / `date_approved` | FK `SET_NULL` / `DateTimeField` | yes | For owner-submitted imports, `approved_by = submitted_by`. |
| `approver_was_owner` | `BooleanField` | no, default `False` | Snapshot at approval. Allows the Owner role to be granted (FR-020). |
| `declined_by` / `date_declined` | FK `SET_NULL` / `DateTimeField` | yes | |
| `cancelled_by` / `date_cancelled` | FK `SET_NULL` / `DateTimeField` | yes | |
| `date_queued` / `date_started` / `date_finished` | `DateTimeField` | yes | `date_finished` is set for COMPLETED and FAILED. |
| `run_attempt` | `PositiveIntegerField` | no, default `0` | Increased each time the scheduler queues the import. The worker ignores stale deliveries. |
| `progress` | `JSONField` | yes | Shape in §3.4. |
| `summary` | `JSONField` | yes | Shape in §3.5. |

**Indexes and constraints**

- `Index(fields=["realm", "-date_created"])` for the list page.
- `Index(fields=["status", "scheduled_start_time"], condition=Q(status=APPROVED))` for the scheduler.
- `CheckConstraint`: `archive_upload_path_id IS NOT NULL OR encrypted_archive_url IS NOT NULL OR status IN (SETUP, CANCELLED, FAILED)`.
- `CheckConstraint`: `start_mode != START_AT_TIME OR scheduled_start_time IS NOT NULL`.

**Relationships**: `Realm 1 — * HistoryImport`; `UserProfile 1 — * HistoryImport`
for each actor FK. A user can't be deleted while referenced, because all
actor FKs use `SET_NULL`.

---

## 2. Status state machine

| Value | Name | Meaning |
|---|---|---|
| 1 | `SETUP` | Created, waiting for the archive (an upload in progress, or a link not yet validated). |
| 2 | `PREVIEWING` | The preview job is queued or running. |
| 3 | `PREVIEW_READY` | Draft. The preview is shown, and channels can be excluded. Not yet submitted. |
| 4 | `AWAITING_APPROVAL` | Submitted by a non-owner. |
| 5 | `APPROVED` | Approved (or owner-submitted). Waiting for `scheduled_start_time` or a scheduler slot. |
| 6 | `QUEUED` | The scheduler published it to the `history_import` queue. Counts toward the 2-run limit. |
| 7 | `RUNNING` | The worker is processing it. `progress.phase` is set. |
| 8 | `COMPLETED` | Final. |
| 9 | `FAILED` | Final (an owner can restart it, which moves it back to `APPROVED`). |
| 10 | `CANCELLED` | Final. |
| 11 | `DECLINED` | Final. |

`FINAL_STATES = {COMPLETED, FAILED, CANCELLED, DECLINED}`. Entering any of
them clears `encrypted_credentials` and deletes `archive_upload_path_id` from
storage, except for `FAILED`: a restart needs the archive. A `FAILED` upload
archive is kept for 7 days, then deleted by the existing daily cleanup
(`delete_old_unclaimed_attachments`-style management task, extended). The
credentials are still wiped.

### Transitions

All transitions are implemented only in `zerver/lib/history_import/transitions.py`.
Each one locks the row with `select_for_update()`, checks the allowed source
states and the actor's permission, writes the audit log entry, and sends the
`history_import` event with `send_event_on_commit`.

| From | To | Trigger | Who (FR-004) |
|---|---|---|---|
| — | `SETUP` | `POST /realm/history_imports` | Import manager |
| `SETUP` | `PREVIEWING` | Upload finished (tusd pre-finish), or link validated | System (from the creator's request) |
| `PREVIEWING` | `PREVIEW_READY` | Preview job succeeded | System; DM to creator |
| `PREVIEWING` | `FAILED` | Archive unreadable or invalid, credentials rejected | System; DM to creator (US2 scenario 5) |
| `PREVIEW_READY` | `PREVIEW_READY` | Change exclusions | Owner, or creator |
| `PREVIEW_READY` | `AWAITING_APPROVAL` | Submit, by a non-owner | Creator |
| `PREVIEW_READY` | `APPROVED` | Submit, by an owner (auto-approved: `approved_by = submitter`, `approver_was_owner = True`) | Owner |
| `AWAITING_APPROVAL` | `APPROVED` | Approve | Owner (logged in, same realm) |
| `AWAITING_APPROVAL` | `DECLINED` | Decline | Owner |
| `PREVIEW_READY`, `AWAITING_APPROVAL` | `CANCELLED` | Cancel | Owner, or creator |
| `APPROVED` | `CANCELLED` | Cancel | Owner only |
| `PREVIEW_READY`, `AWAITING_APPROVAL`, `APPROVED` | same | Change `scheduled_start_time`/`start_mode` (the time only, before submit; after submit the approval stands) | Owner, or creator |
| `PREVIEW_READY`, `AWAITING_APPROVAL`, `APPROVED` | same, **or** `PREVIEWING` | Update the archive link. Same fingerprint: status unchanged. Different: approval fields cleared, exclusions kept for IDs that still exist, then `PREVIEWING` → `PREVIEW_READY` (resubmit needed) | Owner, or creator (link imports only) |
| `APPROVED` | `QUEUED` | Scheduler, when due and fewer than 2 runs are queued or running | System |
| `QUEUED` | `RUNNING` | Worker picks it up | System; audit `STARTED` |
| `RUNNING` | `PREVIEWING` | Fingerprint mismatch at run start, before anything is written (FR-012) | System; DM to creator and owners |
| `RUNNING` | `COMPLETED` | All batches written | System; DM to creator and owners |
| `RUNNING`, `QUEUED` | `FAILED` | Unrecoverable error (link expired, credentials invalid, internal error) | System; DM to creator and owners |
| `FAILED` | `APPROVED` | Restart, re-entering credentials where needed (research R10) | Owner |

Not allowed (they return the `HISTORY_IMPORT_INVALID_STATE` error):

- any edit after `QUEUED`
- cancelling while `QUEUED` or `RUNNING` (spec: "until the run starts")
- changing exclusions after `PREVIEW_READY`
- approving your own non-owner import

---

## 3. JSON shapes

### 3.1 `preview` (FR-011)

```json
{
  "generated_at": "2026-12-12T10:00:00Z",
  "source_workspace_name": "Acme Slack",
  "channels": {
    "create": [{"source_channel_id": "C01", "name": "roadmap", "invite_only": false, "member_count": 12}],
    "merge": [{"source_channel_id": "C02", "source_name": "design", "stream_id": 17, "stream_name": "design",
               "invite_only": true, "users_gaining_access": [{"user_id": 42}, {"source_person_id": "U9", "new_account": true}]}],
    "name_conflicts": [{"source_channel_id": "C03", "source_name": "general", "conflicting_stream_id": 3,
                        "new_name": "general (imported from Slack)"}]
  },
  "people": {"matched": 120, "new": 34, "new_deactivated": 5},
  "role_changes": [{"user_id": 42, "from_role": 400, "to_role": 200},
                   {"source_person_id": "U7", "new_account": true, "to_role": 300}],
  "owner_role_requested": true,
  "volume": {"estimated_messages": 1048000, "files": 32000, "estimated_file_bytes": 81604378624,
             "upload_quota_exceeded": false, "date_range": {"start": "2019-03-01", "end": "2026-11-30"}},
  "warnings": {
    "shared_email": [{"email_redacted": "a***@example.com", "source_person_ids": ["U1", "U2"]}],
    "missing_email": ["U5"],
    "previous_imports_same_workspace": [8]
  }
}
```

- `role_changes` lists only increases (FR-011, FR-020). `to_role` is already
  capped to Administrator when the owner role isn't allowed.
  `owner_role_requested` tells the UI to show "takes effect only if an owner
  approves".
- `email_redacted` keeps warnings useful without exposing every address. The
  full addresses are visible through the API only to import managers who can
  already see the users, and follow the realm's email visibility rules.

### 3.2 `person_mappings`

```json
{"U123": {"user_id": 42, "kind": "matched", "role": 300, "role_changed_from": 400, "is_active": true},
 "U124": {"user_id": 97, "kind": "created", "role": 400, "is_active": false}}
```

`kind` ∈ `matched | created`. `user_id` is filled at run start (people are
created in the writing phase, before message batches). After that the
mapping is immutable for the rest of the run.

### 3.3 `channel_mappings`

```json
{"C01": {"stream_id": 55, "kind": "created"},
 "C02": {"stream_id": 17, "kind": "merged"},
 "C03": {"stream_id": 56, "kind": "created_renamed"},
 "C04": {"kind": "excluded"}}
```

`kind` ∈ `merged | created | created_renamed | excluded`. Every
non-excluded source channel maps to exactly one `stream_id` (FR-022).

### 3.4 `progress` (FR-035, FR-036)

```json
{"phase": "writing",
 "phases": {"downloading_archive": {"done_bytes": 123, "total_bytes": 456},
            "converting": {"done": 1, "total": 1},
            "downloading_files": {"done": 31000, "failed": 12, "total": 32000},
            "writing": {"done_batches": 400, "total_batches": 1049, "messages_written": 400000}},
 "last_written_batch": 399,
 "updated_at": "2026-12-13T02:41:00Z"}
```

`phase` ∈ `downloading_archive | converting | downloading_files | writing`.
`last_written_batch` is updated **in the same transaction** as that batch's
inserts. Progress updates outside writing are throttled to at most one every
5 seconds, which also throttles the events.

### 3.5 `summary` (FR-037)

```json
{"channels_created": 40, "channels_merged": 6, "accounts_created": 34, "accounts_matched": 120,
 "role_changes": 3, "messages_imported": 1047311, "files_imported": 31988,
 "files_not_downloaded": [{"message_id": 9123456, "url_redacted": "https://drive.example.com/x", "reason": "http_404"}]}
```

`reason` ∈ `http_<status> | unreachable | blocked_by_proxy | quota | too_many_retries`.
The list is stored in full. The DM shows the count plus a link to the import
page, which lists all entries.

---

## 4. `Realm.can_import_history_group` (changed: `zerver/models/realms.py`)

| Field | Type | Notes |
|---|---|---|
| `can_import_history_group` | FK → `UserGroup`, `RESTRICT`, non-null (after migration 3) | `REALM_PERMISSION_GROUP_SETTINGS` entry: `allow_nobody_group=False`, `allow_everyone_group=False`, `default_group_name=SystemGroups.ADMINISTRATORS`. Owner-only to change. Guests are excluded by `allow_everyone_group=False`. |

Migrations copy `0681`/`0682`/`0683` (`can_manage_billing_group`). Also update:

- `Realm.property_types`-adjacent lists
- `zerver/lib/events.py` (register `realm_can_import_history_group`)
- `zerver/lib/event_types.py` / `zerver/lib/event_schema.py`
- `web/src/state_data.ts`
- export/import of realms (`zerver/lib/export.py`, `zerver/lib/import_realm.py` group-setting handling, which follows existing group settings automatically through `REALM_PERMISSION_GROUP_SETTINGS`)
- `zerver/lib/test_classes.py` fixtures, if required

`HistoryImport` itself is **not** included in realm exports, following
`RealmExport` and `PreregistrationRealm`, because it holds secrets and
workflow state.

---

## 5. `AuditLogEventType` additions (`zerver/models/realm_audit_logs.py`)

`HISTORY_IMPORT_CREATED`, `HISTORY_IMPORT_SUBMITTED`, `HISTORY_IMPORT_APPROVED`,
`HISTORY_IMPORT_DECLINED`, `HISTORY_IMPORT_STARTED`, `HISTORY_IMPORT_COMPLETED`,
`HISTORY_IMPORT_FAILED`, `HISTORY_IMPORT_CANCELLED`. They use unused values
in the realm range, after `REALM_EXPORT_DELETED = 230` and any values added
since. `extra_data` contents: [contracts/events-and-notifications.md §3](./contracts/events-and-notifications.md#3-audit-log-entries-fr-038).

---

## 6. Validation rules

| Rule | Where | Source |
|---|---|---|
| `source` ∈ {slack, mattermost, microsoft_teams} | view | FR-005 |
| Slack token starts with `xoxb-` and passes `check_slack_token_access(token, SLACK_IMPORT_TOKEN_SCOPES)` at creation | view → `sources/slack.py` | FR-005; reuses the existing check |
| Teams: `tenant_id`, `client_id` are UUIDs, `client_secret` is non-empty; a token exchange succeeds at creation | view → `sources/microsoft_teams.py` | FR-005, R8 |
| Mattermost: no credentials accepted | view | FR-005 |
| Exactly one of upload or `archive_url` | view | FR-006 |
| `archive_url`: scheme `https`, hostname present, no userinfo, ≤ 8 KiB; reachable through `OutgoingSession`; server supports byte ranges | view → `remote_zip.py` | FR-006, FR-031, US6 scenario 4 |
| Upload size ≤ `MAX_WEB_DATA_IMPORT_SIZE_MB` (uploads disabled if it's 0) | tusd pre-create | FR-006, US6 scenario 5 |
| `excluded_source_channel_ids` ⊆ preview's source channel IDs | view | FR-013 |
| `scheduled_start_time` in the future (≥ now − 1 min), ≤ 90 days ahead | view | FR-016 (bound is the planner's decision, to keep stale imports out of the scheduler) |
| Zip safety: no `..`/absolute/symlink entries; expected file patterns per source; expansion ratio and total limits | `archive_safety.py` | Edge cases |
| At most 2 imports `QUEUED`+`RUNNING` per server | scheduler | FR-017 |
| Matched users: same realm, `is_bot=False`, `is_mirror_dummy=False`, `delivery_email__iexact` | `mapping.py` | FR-019 |
| New role = `max(current, mapped)`; Owner only if `approver_was_owner`; skip inactive accounts | `mapping.py` | FR-020 |
| Matched accounts' name, avatar, time zone, settings and `is_active` are never written | `mapping.py` | FR-021 |
| Private source channel + public or web-public Zulip channel of the same name → new private channel with a distinguishing name | `mapping.py` | FR-023 |
| `rendered_content` from the archive is discarded | `writer.py` | FR-030 |
| UserMessage flags ⊆ {read, is_private, starred} | `writer.py` | FR-028 |

---

## 7. Requirement traceability

| FR | Design element |
|---|---|
| FR-001 | `HISTORY_IMPORT_ENABLED`, `HISTORY_IMPORT_ENABLED_REALMS`, `history_import_enabled_for_realm` (R11) |
| FR-002, FR-003, FR-004 | `can_import_history_group`; `permissions.py`; transition table §2 |
| FR-005, FR-006, FR-007 | `POST /realm/history_imports`, tusd branch, `remote_zip.HTTPRangeFile` (R7) |
| FR-008, FR-009 | `encrypted_credentials`, `encrypted_archive_url`, `archive_url_redacted`, wipe on final states (R8) |
| FR-010, FR-011 | Preview job on the high-latency queue; `preview` JSON §3.1 |
| FR-012 | `archive_fingerprint`; link-update and run-start checks; `RUNNING → PREVIEWING` |
| FR-013 | `excluded_source_channel_ids`, frozen after `PREVIEW_READY` |
| FR-014, FR-015 | Submit/approve transitions; owner check in `transitions.py`; DMs (contracts) |
| FR-016, FR-017, FR-018 | `start_mode`, `scheduled_start_time`; scheduler daemon; cancel rules |
| FR-019, FR-020, FR-021 | `mapping.py`; `person_mappings` §3.2; `from_history_import` user creation (R3, R9) |
| FR-022, FR-023, FR-024 | `channel_mappings` §3.3; `create_stream_if_needed`, `bulk_add_subscriptions` (R4) |
| FR-025, FR-026 | Topic constant override; `get_or_create_direct_message_group` (R4) |
| FR-027 | Date-sorted batches with ids increasing in sent time; **partly met**, see R1 |
| FR-028, FR-029, FR-030 | `writer.py` flags, no edit history, bulk insert (no events), emoji conflict rule, forced render (R5, R14) |
| FR-031–FR-034 | `http.py` sessions and host gating; converter `file_fetch_policy`; quota check (R6) |
| FR-035, FR-036 | `progress` §3.4; per-batch transactional checkpoint (R10) |
| FR-037 | `summary` §3.5; completion and failure DMs |
| FR-038 | `AuditLogEventType.HISTORY_IMPORT_*`; role and user audit entries through `do_change_user_role`/`do_create_user` |
| FR-039 | `GET /realm/history_imports`; `settings_history_imports.ts` |
| FR-040 | Help center article + edits (R13) |
