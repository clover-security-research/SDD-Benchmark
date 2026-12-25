# Data Model: History Import

## HistoryImport (new table `zerver_historyimport`)

| Field | Type | Notes |
|-------|------|-------|
| id | AutoField | import ID used in audit log and URLs |
| realm | FK Realm (CASCADE) | |
| created_by | FK UserProfile (SET_NULL) | import manager |
| source | smallint | SLACK / MATTERMOST / MICROSOFT_TEAMS |
| status | smallint | setup, previewing, preview_failed, ready, awaiting_approval, approved, running, completed, failed, cancelled, declined |
| archive_kind | smallint | UPLOAD / LINK |
| archive_path | text null | upload path |
| archive_url | text null | https link (current) |
| archive_fingerprint | char(64) null | sha256 of central-directory listing + size (R6) |
| encrypted_credentials | binary null | Fernet; NULL after terminal state (FR-009) |
| preview | JSON null | see below |
| channel_decisions | JSON | `{source_channel_id: {action: include\|exclude\|merge\|rename, name?}}` |
| scheduled_start | datetime null | null = as soon as approved |
| approved_by / declined_by | FK UserProfile null | |
| approved_at / declined_at | datetime null | |
| date_created, date_submitted, date_started, date_finished | datetime | |
| progress | JSON | phase, counts, checkpoints (R10) |
| summary | JSON null | Completion Summary |
| failure_reason | text null | |

Constraints: partial unique index on `(realm)` where status in
`previewing, awaiting_approval, approved, running` (one active import per
realm; `ready`/`setup` drafts also count — included in the active set).
Index on `(status, scheduled_start)` for the scheduler.

**Transitions**: setup→previewing→(ready|preview_failed);
ready→awaiting_approval (non-owner) | approved (owner);
awaiting_approval→approved|declined|cancelled; approved→running|cancelled;
running→completed|failed; failed→running (resume).
Cancel is refused once `running`. Link/schedule updates allowed only
before `running`.

## Preview (JSON in `HistoryImport.preview`)

`channels_to_create`, `channel_merges[] {source_name, source_id,
target_stream_id, target_name, privacy_mismatch}`, `people_matched`,
`people_new`, `role_increases[] {user_id, from_role, to_role}`,
`message_estimate`, `file_count`, `date_range`, `renumber_tail_size`,
`realm_limit_warnings[]`, `name_adjustments[]`.

## Completion Summary (JSON in `summary`)

`channels_created`, `channels_merged`, `accounts_created`,
`accounts_matched`, `messages_imported`, `files_imported`,
`role_increases`, `failed_files[] {url, reason}`, `org_state_differences[]`.

## Changes to existing models

- `Realm.can_import_history_group` → FK UserGroup (RESTRICT), default
  system group `administrators`.
- `RealmAuditLog` event types: `REALM_HISTORY_IMPORT_CREATED, _SUBMITTED,
  _APPROVED, _DECLINED, _STARTED, _COMPLETED, _FAILED, _CANCELLED`
  (extra_data: import id, actor, counts).
- No per-message import marker (FR-031). `Message` rows are ordinary;
  only IDs of the existing tail change (research R1).
