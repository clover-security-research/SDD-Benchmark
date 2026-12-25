# Data Model: History Import into an Existing Organization

**Feature**: `001-history-import` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

Field names are proposals for implementation; types are Django model field kinds. Imported people, channels, messages and files are ordinary existing rows (`UserProfile`, `Stream`, `Message`, `Attachment`, …) and get no new columns: per the spec, the link to the import lives in the import's records and the audit log.

## New table: `HistoryImport` (`zerver/models/history_imports.py`)

One row per attempt to import a source workspace into an organization.

| Field | Type | Notes |
|-------|------|-------|
| `realm` | FK `Realm`, cascade | Every query is scoped by it |
| `created_by` | FK `UserProfile`, set null | The import manager |
| `source` | small int | `SLACK`, `MATTERMOST`, `MICROSOFT_TEAMS` |
| `archive_type` | small int | `UPLOAD`, `LINK` |
| `archive_upload_path_id` | text, null | Upload storage path; deleted and nulled when the import ends |
| `archive_link_host` | text, null | Hostname only, for display |
| `encrypted_secrets` | binary, null | Encrypted JSON: source credentials and the full archive link. Null once the import ends. Never serialized (research R5) |
| `archive_fingerprint` | char(64), null | Central-directory fingerprint from the preview (research R7) |
| `archive_sha256` | char(64), null | Full-content hash: at upload time, or at run time for links |
| `status` | small int | See "Status" |
| `excluded_channels` | JSON list | Source channel identifiers excluded by the manager |
| `preview` | JSON, null | Current preview: an import plan plus volume figures, flags and conflicts |
| `preview_id` | char(32), null | Changes whenever `preview` is rebuilt or exclusions change it; approvals name it |
| `preview_failure_reason` | small int, null | Fixed reason code |
| `approved_plan` | JSON, null | Copy of the plan at approval; the limit of what the run may do |
| `approved_by` | FK `UserProfile`, set null | Always an owner at the time of approval |
| `date_approved` | datetime, null | |
| `start_when_approved` | bool | |
| `scheduled_start` | datetime, null | Used when `start_when_approved` is false |
| `phase` | small int, null | `DOWNLOADING_ARCHIVE`, `CONVERTING`, `DOWNLOADING_FILES`, `WRITING` |
| `progress` | JSON | Per-phase counts (done / total) and phase start and end times |
| `last_heartbeat` | datetime, null | Stale value marks a dead run |
| `summary` | JSON, null | Completion summary, or what a failed run had written |
| `failure_reason` | small int, null | Fixed reason code (FR-051) |
| `date_created`, `date_submitted`, `date_started`, `date_finished` | datetime | |

**Constraints and indexes**

- At most one row per `realm` with `status` in (`AWAITING_APPROVAL`, `APPROVED`, `RUNNING`): partial unique constraint.
- `approved_by` and `date_approved` are non-null whenever `status` is `APPROVED`, `RUNNING` or `COMPLETED`: check constraint (FR-020, SC-009).
- `encrypted_secrets` is null whenever `status` is `COMPLETED`, `FAILED`, `CANCELLED` or `DECLINED`: check constraint (FR-010).
- Index on (`status`, `scheduled_start`) for the processor; index on (`realm`, `date_created`) for the list.

**Not exported**: the table is listed in `NON_EXPORTED_TABLES` in `zerver/lib/export.py`.

### Status

| Value | Meaning | Spec name |
|-------|---------|-----------|
| `SETUP` | Created; waiting for the upload to finish (uploads only) | Setup |
| `PREVIEWING` | Preview being built | Previewing |
| `PREVIEW_READY` | Preview available; manager may exclude channels, schedule, submit | (between previewing and awaiting approval) |
| `PREVIEW_FAILED` | Preview could not be built; link may be replaced, or the import cancelled | — |
| `AWAITING_APPROVAL` | Submitted by a non-owner, or returned by a run that would exceed its approval | Awaiting approval |
| `APPROVED` | Approval recorded; waits for its start time, then for a free run slot ("waiting" in the UI) | Approved |
| `RUNNING` | Claimed by the processor | Running |
| `COMPLETED` | Terminal | Completed |
| `FAILED` | Terminal | Failed |
| `CANCELLED` | Terminal | Cancelled |
| `DECLINED` | Terminal | Declined |

### Transitions

| From | To | Trigger | Who / condition |
|------|----|---------|-----------------|
| — | `SETUP` or `PREVIEWING` | Create | Import manager; feature available; link passes destination policy |
| `SETUP` | `PREVIEWING` | Upload finished | Creator |
| `PREVIEWING` | `PREVIEW_READY` / `PREVIEW_FAILED` | Preview job | System |
| `PREVIEW_FAILED` | `PREVIEWING` | Update link | Creator or owner |
| `PREVIEW_READY` | `AWAITING_APPROVAL` | Submit | Creator who is not an owner; no blocking conflicts; no other submitted import in the organization |
| `PREVIEW_READY` | `APPROVED` | Submit | Creator who is an owner; recorded as approved by them |
| `AWAITING_APPROVAL` | `APPROVED` | Approve, naming the current `preview_id` | Owner |
| `AWAITING_APPROVAL` | `DECLINED` | Decline | Owner |
| `APPROVED` | `APPROVED` | Reschedule; exclude more channels; update link with the same fingerprint | Creator or owner |
| `AWAITING_APPROVAL` / `APPROVED` | `PREVIEWING` | Update link with a different fingerprint (approval cleared) | Creator or owner |
| `APPROVED` | `AWAITING_APPROVAL` | Re-include a channel; or run finds the actual plan exceeds the approved plan | Creator or owner; system |
| `APPROVED` | `RUNNING` | Start time reached and a run slot is free | System, after re-checking FR-005 |
| `APPROVED` | `APPROVED` | Archive cannot be fetched at run start (start time cleared, notifications sent) | System |
| `RUNNING` | `COMPLETED` / `FAILED` | Run ends, or heartbeat is stale | System |
| `SETUP`, `PREVIEWING`, `PREVIEW_READY`, `PREVIEW_FAILED`, `AWAITING_APPROVAL` | `CANCELLED` | Cancel | Creator or owner |
| `APPROVED` | `CANCELLED` | Cancel | Owner; or system when the creator is no longer an active import manager, the feature is turned off, or the organization is deactivated |
| `SETUP`, `PREVIEWING`, `PREVIEW_READY`, `PREVIEW_FAILED` | `CANCELLED` | Not submitted within the draft expiry | System |

Every transition into a terminal status clears `encrypted_secrets` and deletes the uploaded archive in the same transaction, and writes an audit-log row. `RUNNING` and terminal statuses accept no user changes.

## Import plan (JSON inside `preview` and `approved_plan`)

The plan is what the import will do to the organization. It is computed by one function from the converted (or, for the preview of a link, listed) source data, the exclusions, and the organization's current state.

- `channels_to_create`: list of { source identifier, name, privacy }
- `channel_merges`: list of { source identifier, source name, source privacy, existing channel ID, existing name, existing privacy, existing history visibility, new subscriber IDs, `grants_private_access` (people gaining access to an existing private channel), `widens_private_history` (private source history landing where more people can see it) }
- `channels_not_importable`: list of { source name, reason } (for example an archived channel of the same name)
- `matched_accounts`: list of { export person key, user ID, `is_active` }
- `new_accounts`: { active count, deactivated count, without-email count, `above_member`: list of { export person key, name, role }, `outside_email_restrictions`: list of names }
- `role_elevations`: list of { user ID, current role, resulting role }
- `conflicts`: list of blocking problems (export email belongs to a bot or system account; not enough licenses)
- `direct_message_conversations`: { new count, existing count }
- `conversations_with_existing_messages`: count (research R2)

Preview-only additions: `volume` { message count, file count, earliest and latest message time, `is_estimate` }, `duplicate_of_import_id` (same archive as an earlier import), and display names for the people and channels referenced.

### Plan comparison (FR-021)

At run start, `actual` is computed from the fully downloaded archive and the current organization, and compared with `approved_plan`. The run stops before writing and returns to `AWAITING_APPROVAL` if any of the following holds:

- `actual.role_elevations` contains a user not in the approved list, or a higher resulting role for a listed user.
- `actual.matched_accounts` contains a user ID not in the approved list.
- `actual.channel_merges` contains an existing channel not merged in the approved plan, or a merge whose new subscribers for an existing private channel are not a subset of the approved ones.
- `actual.new_accounts.above_member` contains an entry not approved, or the total of new accounts exceeds the approved total by more than the tolerance (research R7).
- `actual.conflicts` is non-empty.

Doing less than approved (fewer matches, fewer subscribers, a person since deactivated) is not an excess. The write step applies the intersection of the approved and actual plans.

## Completion summary (JSON in `summary`)

`channels_created`, `channels_merged`, `accounts_created`, `accounts_matched`, `role_changes_applied`, `messages_imported`, `files_imported`, `files_not_downloaded`: list (capped, with a total) of { file name, channel or conversation, message time, reason code }, and for a failed run `phase_reached` plus the same counts for what had been committed.

## Changes to existing models

- **`Realm`** (`zerver/models/realms.py`): new `can_import_history_group` FK to `UserGroup` (`on_delete=RESTRICT`), registered in `REALM_PERMISSION_GROUP_SETTINGS` with default `SystemGroups.ADMINISTRATORS`, `allow_nobody_group=True`, `allow_everyone_group=False`, `allow_internet_group=False`. Added by a schema migration plus a backfill migration setting it to each organization's Administrators group, following the existing pattern for realm group settings. Changeable by owners only.
- **`AuditLogEventType`** (`zerver/models/realm_audit_logs.py`): `HISTORY_IMPORT_CREATED`, `_SUBMITTED`, `_APPROVED`, `_DECLINED`, `_REAPPROVAL_REQUIRED`, `_STARTED`, `_COMPLETED`, `_FAILED`, `_CANCELLED`, and `REALM_PROPERTY_CHANGED` coverage for the new group setting through the existing mechanism. `extra_data` carries `history_import_id` and summary counts, never credentials or links.
- **`RealmAuditLog` rows written by existing actions during a run** (`USER_CREATED`, `USER_ROLE_CHANGED`, `SUBSCRIPTION_CREATED`, channel creation): `acting_user` is the approving owner and `extra_data` gains `history_import_id` (research R16).

## Validation rules (from the requirements)

| Rule | Source |
|------|--------|
| `source` is one of the three supported values; credentials match the source (Slack token present and well-formed; Graph credentials present; none for Mattermost) | FR-006 |
| Upload size ≤ `MAX_WEB_DATA_IMPORT_SIZE_MB`; links must be `https` and pass the destination policy at creation, at preview and at run | FR-007, FR-042 |
| Scheduled start is in the future when set | FR-018 |
| Excluded channels must exist in the preview | FR-017 |
| Submit refused while `conflicts` is non-empty or another import in the organization is submitted | Edge cases |
| Approve refused unless the caller is an owner and names the current `preview_id` | FR-004, research R7 |
| A matched account is a human, non-system `UserProfile` in the same organization whose `delivery_email` equals the export email ignoring case | FR-023 |
| Roles only rise; deactivated accounts are untouched apart from message attribution | FR-026 to FR-028 |

## Server configuration (not stored in the database)

See [contracts/server-settings.md](./contracts/server-settings.md).
