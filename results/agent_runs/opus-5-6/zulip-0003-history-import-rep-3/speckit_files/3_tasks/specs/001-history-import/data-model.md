# Data Model: History Import

New models live in `zerver/models/history_imports.py`. All are realm-scoped, and lookups always filter by realm. Decisions are explained in [research.md](research.md).

## Changes to existing models

| Model | Field | Notes |
|---|---|---|
| `Realm` | `can_import_history_group` (FK `UserGroup`) | Entry in `REALM_PERMISSION_GROUP_SETTINGS`: default Administrators, `allow_nobody_group=True`, `allow_everyone_group=False`. Added with the usual three migrations (nullable, backfill, non-null) |
| `Realm` | `message_history_version` (int, default 0) | 0 = ID ordering. Exported with the realm, so re-imported organizations keep the right order |
| `Realm` | `first_visible_message_date_sent` (datetime, null) | Boundary for the history limit when ordering by sent time |
| `Message` | Index `(realm, recipient, upper(subject), date_sent DESC, id DESC)` where `is_channel_message` | `AddIndexConcurrently`, non-atomic migration |
| `AuditLogEventType` | See [Audit events](#audit-events) | |

`can_import_history(user)` is the only permission check: active, not a bot, not a guest, and (owner or in the group). Owners pass even if the group is Nobody.

## HistoryImport

| Field | Type | Notes |
|---|---|---|
| `realm` | FK | |
| `creator` | FK UserProfile | Never changes |
| `manager` | FK UserProfile | Whose channel permissions apply; normally the creator (R13) |
| `source` | small int | Slack, Mattermost, Microsoft Teams |
| `source_workspace_id`, `source_workspace_name` | text | Used to detect a repeated import |
| `status` | small int | See below |
| `waiting_reason` | small int, null | Only while waiting |
| `archive_kind` | small int | Upload or link |
| `archive_path_id`, `archive_file_name` | text, null | Upload only |
| `encrypted_archive_url`, `encrypted_credentials` | binary, null | Null after cleanup |
| `current_plan` | FK `HistoryImportPlan`, null | |
| `approved_plan` | FK `HistoryImportPlan`, null | Null means not approved |
| `approver`, `approved_at` | FK / datetime, null | Creator, for an owner's own submission |
| `declined_by`, `cancelled_by` | FK, null | |
| `confirmed_duplicate` | bool | Required if the workspace was imported before |
| `scheduled_start` | datetime, null | Null = as soon as approved |
| `phase`, `progress` | small int / JSON | Counts only, never names |
| `lease_token`, `lease_expires_at` | UUID / datetime, null | |
| `failure_code` | small int, null | Fixed set, translated for display |
| `summary` | JSON, null | |
| `revision` | int | Incremented on every visible change |
| `date_created`, `date_submitted`, `date_started`, `date_finished`, `resume_deadline`, `last_activity` | datetime | |

Constraints:

- Partial unique index on `realm` where status is Running: the database guarantees one run per organization.
- Check: `approved_plan` is set if and only if `approver` is set.
- Index `(status, scheduled_start)` for claiming.

### States

```text
 AWAITING_ARCHIVE -> PREPARING -> READY -> AWAITING_APPROVAL -> APPROVED -> RUNNING -> COMPLETED
                        |  ^        |            |   ^             |           |
                        v  |        |            v   |             |           v
                 PREPARE_FAILED     +--(owner)--------------------->        FAILED --(resume)--> RUNNING
                                                 DECLINED                      |
                                                                               v
          any state before RUNNING -> CANCELLED                             EXPIRED
```

| From | Event | To | Who |
|---|---|---|---|
| AWAITING_ARCHIVE | Archive supplied | PREPARING | Creator, owner |
| PREPARING | Plan built / failed | READY (AWAITING_APPROVAL if a non-owner's import was already submitted) / PREPARE_FAILED | System |
| PREPARE_FAILED | New archive or credentials | PREPARING | Creator, owner |
| READY | Submit, by a non-owner | AWAITING_APPROVAL | Creator |
| READY | Submit, by an owner | APPROVED | Owner |
| AWAITING_APPROVAL | Approve / decline | APPROVED / DECLINED | Owner |
| AWAITING_APPROVAL, APPROVED | Different archive | PREPARING, approval cleared | Creator, owner |
| APPROVED | Manager or approver no longer qualifies | AWAITING_APPROVAL | System |
| APPROVED | Claimed and all checks pass | RUNNING | System |
| RUNNING | Finished / unrecoverable error | COMPLETED / FAILED | System |
| FAILED | Resume, within 7 days | RUNNING when claimed | Creator, owner |
| FAILED | 7 days pass | EXPIRED | System |
| Before RUNNING | Cancel (owner; creator only before approval), or 30 days unsubmitted or unapproved | CANCELLED | Person, system |

Rules:

- Every transition locks the row and checks the expected current status in one transaction. Start and cancel therefore cannot both win.
- After a different archive replaces a submitted one, a successful preview returns to AWAITING_APPROVAL and owners are notified again. For an owner's own import it returns to READY.
- Replacing a link with the same archive changes only the encrypted link.
- "Waiting" is APPROVED plus a `waiting_reason`: `other_import_running`, `server_busy`, `link_unavailable`, `credentials_needed`, `licenses`, `disk_space`, `feature_disabled`.
- An interrupted run stays RUNNING with an expired lease, and is resumed automatically. FAILED is for errors a retry did not fix.
- Resuming rechecks the manager's permission, the approver and the archive, against the same approved plan.
- Entering COMPLETED, DECLINED, CANCELLED or EXPIRED clears secrets and deletes the archive and temporary data. Cleanup is idempotent and retried by a sweep.

## HistoryImportPlan

Immutable once created; a change creates a new row.

| Field | Type | Notes |
|---|---|---|
| `history_import` | FK | |
| `digest` | char(64) | SHA-256 of canonical `effects`, exclusions, roster and both archive digests |
| `contents_digest`, `metadata_digest` | char(64) | R4 |
| `roster` | JSON | Snapshot (R5) |
| `excluded_channel_keys` | JSON list | |
| `effects` | JSON | Below |
| `date_created` | datetime | |

`effects`, validated by a Pydantic model with a `version`:

| Section | Content |
|---|---|
| `channels[]` | Source key, name, privacy, message estimate, `action` (create, merge, separate, excluded), resulting name, target channel ID, reason, `subscriber_keys`, `people_gaining_access`, `existing_members_gaining_history` |
| `people[]` | Source key, `action` (match, create_active, create_deactivated, placeholder), matched user ID, current role, resulting role, reason, `merged_source_keys` |
| `access` | Derived: role increases, new accounts above member, additions to existing private channels |
| `licenses` | Active accounts added, available, whether enough |
| `volume` | Estimated messages, files, bytes, date range |
| `warnings[]` | Duplicate workspace, retention policy, history limit, quota, disk space, converter limitations |

When the manager cannot see a conflicting channel, the entry says only `name_unavailable`. The target ID is not stored in the shown data (FR-015).

## Mapping tables

| Model | Key fields | Purpose |
|---|---|---|
| `HistoryImportUser` | `history_import`, `source_key`, `user_profile`, `action`, `role_before`, `role_after` | Person mapping and provenance |
| `HistoryImportChannel` | `history_import`, `source_key`, `stream`, `action`, `reason` | Channel mapping |
| `HistoryImportMessage` | `history_import`, `source_key` (32-byte hash), `message_id` (bigint, **no foreign key**), `BigAutoField` ID | Message provenance and exactly-once writes |
| `HistoryImportFile` | `history_import`, `source_key`, `path_id`, `display_url` (secrets removed), `file_name`, `size`, `status`, `failure_reason`, `attempts` | File ledger and list of failures |

Constraints: `(history_import, source_key)` is unique in every table; `HistoryImportMessage.message_id` is unique. Provenance is kept after the import completes and after a message is deleted.

File status: pending, stored, failed. Reasons: `not_found`, `access_denied`, `host_not_allowed`, `too_large`, `quota_exceeded`, `timed_out`, `network_error`. No response content is stored.

**Data export.** The tables are listed in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES`: one holds secrets, and message IDs are not remapped. Provenance is therefore lost if the organization is later moved to another server. This is documented.

## Rules applied when resolving a plan

**People**, in order:

1. Bot or app → placeholder. Never matched, no role.
2. No usable email → placeholder, deactivated.
3. Email equals an existing non-bot account's `delivery_email` (ignoring case, same realm) → match. Active accounts get `max(current, mapped)` if active in the source. Deactivated accounts get no role change and no subscriptions.
4. External person → placeholder.
5. Otherwise → new account. Active only if active in the source and `get_realm_email_validator` accepts the address.

Source people sharing an email become one person, with the role taken from active entries only.

**Role order** is Guest < Member < Moderator < Administrator < Owner. Stored role numbers run the other way, so comparisons use a named helper.

**Channels**, in order: excluded → no conflicting name (create) → archived name match (separate) → manager cannot access or add subscribers (separate) → target audience wider (separate) → merge. Source channels whose names collide with each other after normalization get distinct names.

**At run time** the plan is resolved again against current data and combined with the approved one:

| Difference | Result |
|---|---|
| Role now lower in the source, or account now deactivated | Lower or no grant |
| Current Zulip role is lower than when approved | No role grant: someone lowered it deliberately |
| Current Zulip role is higher than when approved | Keep the higher of current and approved |
| Matched account no longer exists | New **deactivated** account |
| New match appeared since approval | Attribute history to it; no role or private-channel grant beyond the plan |
| Planned merge no longer allowed, or more people could read it | Separate channel |
| Planned new channel's name now exists | Separate channel; never an unapproved merge |
| Email no longer permitted | Deactivated account |

## Audit events

`HISTORY_IMPORT_CREATED`, `_SUBMITTED`, `_APPROVED`, `_DECLINED`, `_APPROVAL_WITHDRAWN`, `_LINK_REPLACED`, `_STARTED`, `_COMPLETED`, `_FAILED`, `_RESUMED`, `_CANCELLED`, `_EXPIRED`.

`extra_data` always has `history_import_id`. Existing event types written by a run (user created, role changed, channel created, subscription created, group membership) also get `history_import_id`, `history_import_creator_id` and `history_import_approver_id`. Actions that write them gain an optional audit-context argument.
