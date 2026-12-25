# Data Model: History Import

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

New models live in `zerver/models/history_imports.py`. All are organization-scoped through `HistoryImport.realm`, and every lookup from a request filters on `realm` (FR-004).

## Changes to existing models

| Model | Change | Notes |
|---|---|---|
| `Realm` | `can_import_history_group` (FK to `UserGroup`) | Standard sequence for a group setting: add nullable, backfill, make non-null |
| `RealmAuditLog` | New event types; no schema change | See [Audit events](#audit-events) |
| `Message`, `UserMessage` | None | No column or index changes on these tables |

All new tables start empty and the `Realm` change follows an established pattern, so the migrations can run online.

## HistoryImport

One attempt to bring one source workspace into an organization.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, cascade | |
| `creator` | FK `UserProfile` | |
| `source` | small int | Slack, Mattermost, Microsoft Teams |
| `source_workspace_id`, `source_workspace_name` | text, null | From the archive or source API. Used to warn about repeat imports |
| `archive_kind` | small int, null | Upload or link |
| `archive_path_id`, `archive_file_name` | text, null | Uploads only. Path never exposed |
| `archive_size_bytes` | bigint, null | |
| `archive_identity` | char(64), null | Set by the preview (R4) |
| `archive_sha256` | char(64), null | Full hash, recorded when the run downloads |
| `archive_check_pending` | bool | The link was replaced and its archive is not yet confirmed to be the same. The run cannot start meanwhile. Added during implementation |
| `status` | small int | See [States](#states) |
| `paused_reason` | small int, null | Only when `running`: archive link or credentials need replacing, or disk or upload storage is full |
| `blocked_reason` | small int, null | Only when `approved` and due: queued, licenses or disk space |
| `failure_reason` | small int, null | Fixed codes; never free text |
| `phase`, `progress` | small int, JSON | Counts only |
| `scheduled_for` | datetime, null | Null means start as soon as approved |
| `plan_hash` | char(64), null | Current plan (R6) |
| `submitted_by`, `approved_by`, `declined_by`, `cancelled_by` | FK `UserProfile`, null | |
| `approved_plan_hash` | char(64), null | Must equal `plan_hash` for a run to start |
| `preview_summary` | JSON, null | Counts, estimates, warnings, hosts |
| `result_summary` | JSON, null | Counts and skipped effects |
| `lease_owner`, `lease_expires_at` | text, datetime, null | Claimed work (R2) |
| `crash_count` | small int | Crashes since the work last advanced; the import fails at 3. Added during implementation |
| `date_created`, `date_last_activity`, `date_submitted`, `date_approved`, `date_started`, `date_finished` | datetime | |

**Indexes**: `(realm, -date_created)` for the list; `(status, scheduled_for)` for claiming.

**Constraints**: partial unique index on `realm` where `status = running`, guaranteeing one run per organization in the database.

**Validation**

- Slack requires a bot token; Teams requires a tenant ID, client ID and client secret; Mattermost takes none.
- Archive links must be `https`, with no user info, and at most 4,096 characters.
- `scheduled_for` must be in the future when set.

### States

```text
setup ──▶ previewing ──▶ ready_to_submit ──▶ awaiting_approval ──▶ approved ──▶ running ──▶ completed
  ▲           │                  │                  │                  │            └──────▶ failed
  └───────────┘                  └── owner submits ─┼─────────────────▶│
 preview failed                                     └──▶ declined
```

| From | To | Trigger |
|---|---|---|
| `setup` | `previewing` | Archive and any credentials provided |
| `previewing` | `ready_to_submit` | Preview built |
| `previewing` | `setup` | Preview failed; reason shown |
| `ready_to_submit` | `awaiting_approval` | Non-owner submits |
| `ready_to_submit` | `approved` | Owner submits, making the same decisions (FR-022) |
| `awaiting_approval` | `approved`, `declined` | Current owner decides |
| `ready_to_submit`, `awaiting_approval`, `approved` | `previewing` | Different or unconfirmed archive |
| `awaiting_approval`, `approved` | `ready_to_submit` | Exclusions or decisions changed |
| `approved` | `awaiting_approval` | At start: creator or approver no longer qualifies (FR-026) |
| `approved` | `running` | Due, all start checks pass, slot free |
| `running` | `completed`, `failed` | Run ends |
| Any before `running` | `cancelled` | Owner; or the creator, before approval |
| Any before `running` | `expired` | 30 days without activity. `approved` with a future start is exempt |

Every transition locks the row with `select_for_update` and checks the current status. `completed`, `failed`, `cancelled`, `declined` and `expired` are final: entering one deletes the secrets, uploaded archive and temporary data.

Changing only `scheduled_for`, or the link to an archive with the same identity, does not change the state.

## HistoryImportSecret

| Field | Type | Notes |
|---|---|---|
| `history_import` | OneToOne, cascade | |
| `encrypted_archive_url` | binary, null | |
| `encrypted_credentials` | binary, null | JSON, source-specific |
| `date_updated` | datetime | |

Encrypted with `SecretBox` (R11). `__str__` and `__repr__` never include values.

## HistoryImportPerson

One row per source person. Holds the preview, the approval and the outcome.

| Field | Type | Notes |
|---|---|---|
| `history_import`, `source_id` | FK, text | Unique together |
| `source_name` | text | |
| `source_email` | text, null | Shown only to viewers entitled to it. Cleared when the import ends |
| `source_role`, `source_is_active` | text, bool | |
| `kind` | small int | Matched, new active, new deactivated, placeholder |
| `reason` | small int, null | For deactivated accounts: no email, shared email, outside sign-up restrictions, deactivated in source |
| `user_profile` | FK, null | Matched account, or the created one |
| `reserved_user_id` | int, null | For new accounts, reserved before conversion |
| `current_role`, `proposed_role` | small int | `current_role` null for new accounts |
| `role_increase_approved_by` | FK `UserProfile`, null | Null means not approved |
| `outcome` | small int, null | Created, matched, role raised, role increase skipped |

A person **needs role approval** if `proposed_role` is above Member, or is higher than `current_role`. This includes a guest becoming a member.

## HistoryImportChannel

| Field | Type | Notes |
|---|---|---|
| `history_import`, `source_id` | FK, text | Unique together |
| `source_name`, `source_description`, `source_is_private` | text, text, bool | |
| `source_member_ids` | JSON | Source IDs of current members, to compute who would gain access. Added during implementation |
| `estimated_messages` | int | |
| `excluded` | bool | |
| `target_stream` | FK `Stream`, null | Name match, if any |
| `target_privacy` | small int, null | At preview time; compared again at run time |
| `merge_rule` | small int | No match, automatic (public to public), needs decision |
| `merge_approved_by` | FK `UserProfile`, null | Required for "needs decision" |
| `final_name` | text | Name if created separately |
| `stream` | FK `Stream`, null | Channel actually used |
| `outcome` | small int, null | Created, merged, separate, excluded |

**Rules**

- An archived channel is never a target.
- `merge_approved_by` may be set only by someone who can add subscribers to a private target (FR-036).

## HistoryImportFile

| Field | Type | Notes |
|---|---|---|
| `history_import`, `source_key` | FK, text | Unique together |
| `host` | text | |
| `file_name` | text | |
| `path_id` | text, null | Reserved storage path |
| `status` | small int | Pending, stored, failed, blocked |
| `failure_reason` | small int, null | Not found, needs sign-in, timed out, too large, storage full, not allowed, other |
| `size_bytes`, `content_type` | bigint, text, null | Of the stored file, for the `Attachment` created with its message. Added during implementation |

The full URL is **not** stored here: it may contain a token. It stays in the run's working directory, which is deleted at the end.

## MessageIdBlock

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, cascade | |
| `history_import` | OneToOne, cascade | Added in delivery phase 2, before any block exists in production |
| `first_id`, `last_id` | int | Contiguous and never reused |
| `last_written_id` | int, null | Resume point |
| `content_digest` | char(64) | Of the converted messages; must match when resuming after conversion is repeated |

**Constraints**: `last_id >= first_id`; `first_id` unique.

**Derived**: an organization uses `sent_time` ordering if it has a block. The list of blocks per organization is cached, and invalidated when one is created.

**Lookup for FR-044**: the message's organization has a block with `first_id <= message_id <= last_id`; from there, `history_import.creator` and `approved_by`.

## Exports and deletion

- `zerver/lib/export.py` requires every table to be classified. All of these go in `NON_EXPORTED_TABLES`. If an organization has blocks, its export sets `sort_by_date`, so that it is re-imported with messages sorted by sent time and needs no blocks. (Without this, the importer keeps the order of IDs. Found during implementation.) Its import history does not carry over; the help center should say so.
- Deleting an organization cascades to all of these, and must also delete any uploaded archive.
- `creator`, `approved_by` and similar use the same deletion behavior as other acting-user fields, so deleting an account does not delete the record.

## Audit events

| Event | Acting user |
|---|---|
| `HISTORY_IMPORT_CREATED`, `_LINK_REPLACED`, `_CREDENTIALS_REPLACED`, `_SUBMITTED`, `_APPROVED`, `_DECLINED`, `_CANCELLED` | Whoever acted |
| `HISTORY_IMPORT_APPROVAL_WITHDRAWN`, `_STARTED`, `_COMPLETED`, `_FAILED`, `_EXPIRED` | Creator, with `automatic: true` if nobody acted |

`extra_data` holds `history_import_id` and, for approvals, the `plan_hash` and approved decisions. It never contains links, credentials or message content.
