# Data Model: History Import into an Existing Organization

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Models live in `zerver/models/history_imports.py` (new) and
`zerver/models/realms.py` (existing). Every new table has a migration. Each
migration must be safe with the previous release's code still running
(`docs/subsystems/schema-migrations.md`). That means additive changes only in
the first release, with nullable or defaulted columns, and no drops in the same
release.

## Entities

### HistoryImport

One attempt to import a source archive into an organization. Corresponds to
"History Import" in the spec's Key Entities.

| Field | Type | Notes |
|-------|------|-------|
| `id` | auto | |
| `realm` | FK `Realm`, indexed | The target organization. |
| `created_by` | FK `UserProfile` | The import manager (or owner). |
| `source` | small int choices | `slack`, `mattermost`, `microsoft_teams`. |
| `archive_kind` | small int choices | `upload` or `link`. |
| `archive_link` | URLField, nullable | HTTPS link; not copied (R-4). Replaceable until running (FR-005). |
| `archive_upload_path` | CharField, nullable | Set only for `upload`; points to a temporary upload. |
| `status` | small int choices | `setup`, `previewing`, `previewed`, `awaiting_approval`, `approved`, `running`, `completed`, `failed`, `cancelled`, `declined`. `previewed` is the state after the preview is stored and before submission (tasks.md D1). |
| `needs_approval` | bool | `True` when `created_by` is not an owner (FR-010, FR-011). |
| `scheduled_start` | DateTime, nullable | Null means "as soon as approved" (FR-012). |
| `approved_by` | FK `UserProfile`, nullable | Set on approve or decline (FR-016). |
| `approved_at` | DateTime, nullable | |
| `declined_at` | DateTime, nullable | |
| `excluded_source_channels` | JSON list of source channel keys | Set before submission only (FR-009). Frozen at submit. |
| `preview_summary` | JSON, nullable | Counts from FR-008 (channels to create and merge, people matched and created, message estimate, file count, date range). |
| `completion_summary` | JSON, nullable | Counts from FR-041 plus failed-file list. |
| `phase` | small int choices, nullable | `downloading_archive`, `converting`, `downloading_files`, `writing` (FR-040). |
| `phase_counts` | JSON, nullable | Live counts per phase. |
| `failure_reason` | CharField, nullable | Includes "archive link expired" (Assumptions). |
| `created_at`, `updated_at`, `started_at`, `completed_at` | DateTime | |

Validation and state rules:

- Non-owner submission sets `needs_approval = True`, and status moves to `awaiting_approval` only after owner notification is sent (FR-010).
- Owner submission moves straight to `approved` (FR-011).
- Only `setup`, `previewing`, `previewed`, `awaiting_approval`, and `approved` (before start) allow editing `scheduled_start` and `archive_link` (FR-014). `archive_link` editing is rejected once `running`. `excluded_source_channels` is editable only in `previewed` (tasks.md D1).
- Only `approved` (not started) can be cancelled by an owner (FR-014). `running` cannot be cancelled in this feature.
- `declined` is terminal. `completed`, `failed`, and `cancelled` are terminal, and `failed` may be retried with a fresh link, going back to `approved` without new approval (Assumptions).
- At most two `running` rows per server (FR-050), enforced at claim time (R-7).

### SourceCredentials

Held on the `HistoryImport` row for the duration of a run and cleared on
terminal states (FR-044, R-8).

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | OneToOne FK, cascade | |
| `slack_bot_token` | CharField, nullable | Sensitive; storage approach per R-8 (open). |
| `teams_graph_credentials` | JSON, nullable | Sensitive; same treatment. |

The spec calls this out as its own entity. Keeping it in a separate table lets
the cleanup be a single delete (FR-044).

### PersonMapping

The link from an export person to an organization account (spec Key Entities).

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | FK, indexed | |
| `source_person_key` | CharField | Source's own user id. |
| `email_normalized` | CharField | Lowercased email. Empty when missing (Assumptions). |
| `user_profile` | FK `UserProfile`, nullable until resolved | The matched or created account, or a placeholder. |
| `action` | small int choices | `matched`, `created`, `placeholder`. |
| `resulting_role` | small int | Realm role after applying FR-022 (`max` of current and mapped). |
| `resulting_is_active` | bool | Source active and Zulip account not deactivated (FR-020, FR-021). |

Unique: (`history_import`, `source_person_key`). Email collisions between two
source accounts map both to one `PersonMapping` target (Assumptions).

### ChannelMapping

The link from a source channel to an organization channel (spec Key Entities).

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | FK, indexed | |
| `source_channel_key` | CharField | |
| `stream` | FK `Stream`, nullable until created or merged | |
| `action` | small int choices | `merged` (case-insensitive name match to an active channel, FR-025), `created` (FR-026), `excluded` (FR-009). |

Unique: (`history_import`, `source_channel_key`). A match to an archived channel
is treated as no match (Assumptions).

### ConversationMapping

Maps a source direct message or group direct message to a Zulip
`Recipient` (direct message group), so that imports join an existing
conversation (FR-029). Unique on (`history_import`, `source_conversation_key`).

### ImportedMessage (mapping, not the message itself)

The idempotency record from R-5. The message itself is an ordinary `Message`
row (FR-033). This table only enables resume and no-duplicate behavior.

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK `Realm` | |
| `source_message_key` | CharField | Built from source type, conversation key, source timestamp, author key, and source message id where present (R-5). |
| `message` | FK `Message` | |

Unique: (`realm`, `source_message_key`). This makes a second run of the same
archive a no-op for messages already imported by a completed run.

### ImportBatchCheckpoint

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | FK | |
| `phase` | small int | `writing` or `downloading_files`. |
| `batch_index` | int | |
| `committed_at` | DateTime | |

Unique: (`history_import`, `phase`, `batch_index`). On resume the run skips
recorded batches (FR-049).

### ImportedFile (mapping)

Ties a source file to the Zulip upload and to failure state, so a run can
report failed files (FR-039, FR-041).

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | FK | |
| `source_file_key` | CharField | |
| `attachment` | FK `Attachment`, nullable | Set on success. |
| `source_url` | URLField | Original link, kept on failure (FR-039). |
| `failed` | bool | |
| `failure_reason` | CharField, nullable | |

Unique: (`history_import`, `source_file_key`).

## Changes to existing models

### Realm

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `history_import_enabled` | bool | `False` | Per-organization flag (FR-046), set by management command for design partners (R-9). |
| `can_import_history_group` | FK `UserGroup` | the administrators group | Group setting, follows the pattern of `can_create_bots_group`. Plus owners always allowed (FR-006). |

Both need migrations. The `UserGroup` FK follows the same migration pattern
as the existing group settings, using `RESTRICT` on delete.

### RealmAuditLog

New event types, numbered after `REALM_EXPORT_DELETED = 230`, the highest
value in `zerver/models/realm_audit_logs.py` (tasks.md D4). Values start at 231: `HISTORY_IMPORT_CREATED`,
`HISTORY_IMPORT_SUBMITTED`, `HISTORY_IMPORT_APPROVED`,
`HISTORY_IMPORT_DECLINED`, `HISTORY_IMPORT_STARTED`,
`HISTORY_IMPORT_COMPLETED`, `HISTORY_IMPORT_FAILED`,
`HISTORY_IMPORT_CANCELLED` (FR-043). Each entry stores the import id and summary
counts in `extra_data`.

## Relationships

```text
Realm 1 ── * HistoryImport * ── 1 UserProfile (created_by, approved_by)
HistoryImport 1 ── 0..1 SourceCredentials
HistoryImport 1 ── * PersonMapping ── 0..1 UserProfile
HistoryImport 1 ── * ChannelMapping ── 0..1 Stream
HistoryImport 1 ── * ConversationMapping
HistoryImport 1 ── * ImportBatchCheckpoint
HistoryImport 1 ── * ImportedFile ── 0..1 Attachment
Realm 1 ── * ImportedMessage ── 1 Message
```

## State transitions

```text
setup ──► previewing ──► previewed ──► awaiting_approval ──► approved ──► running ──► completed
  │            │                 │                │           │
  │            │                 └──► declined    └──► cancelled (owner, before running)
  │            │                                              │
  │            └────────────────────────────────────────────► failed ──► approved (retry with fresh link)
  └──► (owner submission skips awaiting_approval) ──► approved
```

## Notes for the migration review

- New tables only, plus two nullable or defaulted columns on `Realm`. No
  column is dropped or renamed.
- The `Realm` group setting default must be computed in the migration
  (administrators group), following the existing group-setting migrations.
- Index needs: `HistoryImport(realm, status)`, unique keys listed above,
  and `ImportedMessage(realm, source_message_key)`.
