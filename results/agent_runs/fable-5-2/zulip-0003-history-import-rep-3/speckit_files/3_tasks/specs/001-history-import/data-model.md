# Data Model: History Import into an Existing Organization

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New models live in a new module `zerver/models/history_imports.py`. Field
names are proposals; the implementation follows the conventions of
`RealmExport` in `zerver/models/realms.py`. All new tables carry a `realm`
foreign key and every query filters on it.

## New: `HistoryImport`

One attempt to bring a source workspace into one organization.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK `Realm`, cascade | Indexed with `status`. |
| `source` | small int | `SLACK`, `MATTERMOST`, `MICROSOFT_TEAMS`. |
| `status` | small int | See state machine below. |
| `creator` | FK `UserProfile`, `SET_NULL` | The import manager who created it. |
| `date_created` | datetime | |
| `archive_kind` | small int | `UPLOAD` or `LINK`. |
| `uploaded_archive_path_id` | text, null | Path in the upload backend (tus), for `UPLOAD`. |
| `uploaded_archive_filename` | text, null | Display only. |
| `encrypted_archive_url` | binary, null | AES-GCM; for `LINK`. Never serialized. |
| `archive_url_host` | text, null | Host only, for display. |
| `encrypted_source_credentials` | binary, null | AES-GCM. Cleared on terminal states. Never serialized. |
| `channel_exclusions` | JSON list | Source channel keys. |
| `conflict_resolutions` | JSON object | Source channel key to `{action: merge \| separate \| exclude, new_name?}`. |
| `plan` | JSON, null | The preview (versioned structure, see below). |
| `plan_digest` | char(64), null | SHA-256 of the canonical plan including exclusions and resolutions. |
| `archive_fingerprint` | JSON, null | Upload: `{sha256}`. Link: `{size, central_directory_sha256, entry_sha256s}`. |
| `people_fingerprint` | char(64), null | See research R4. |
| `preview_failure_reason` | text, null | User-presentable; no secrets or full URLs. |
| `submitted_by` | FK `UserProfile`, `SET_NULL`, null | |
| `date_submitted` | datetime, null | |
| `approved_by` | FK `UserProfile`, `SET_NULL`, null | Must be an owner; must differ from `creator` when the plan has `requires_second_owner`. |
| `date_approved` | datetime, null | |
| `approved_plan_digest` | char(64), null | The digest that was approved. |
| `declined_by`, `date_declined` | FK / datetime, null | |
| `cancelled_by`, `date_cancelled` | FK / datetime, null | |
| `scheduled_start` | datetime, null | Null means "as soon as approved". |
| `date_started`, `date_completed`, `date_failed` | datetime, null | |
| `last_heartbeat` | datetime, null | Written by the run worker. |
| `progress` | JSON | `{phase, counts, last_written_batch}`; phases `downloading_archive`, `converting`, `downloading_files`, `writing`. |
| `failure_reason` | text, null | |
| `is_resumable` | bool | Set on failure. |
| `summary` | JSON, null | Completion summary, including files not downloaded (sanitized URL, reason). |

**Constraints and indexes**

- Index `(realm, status)`; index `(status, scheduled_start)` for the
  scheduler.
- Check constraint: `approved_by` and `approved_plan_digest` are both null or
  both set.
- "One running import per organization" is enforced by the scheduler under a
  realm row lock, with a partial unique index on `realm` where
  `status = RUNNING` as a backstop.

**Validation rules** (from requirements)

- `archive_kind = LINK` requires an `https` URL that passes the outbound
  destination check at creation and on every update (FR-008, FR-056, Story 8
  scenario 2).
- `UPLOAD` is refused when `MAX_WEB_DATA_IMPORT_SIZE_MB` is `0`; size is
  limited by that setting (FR-008).
- Credentials required by source: Slack bot token; Graph credentials for
  Teams; none for Mattermost (FR-007).
- `channel_exclusions` and `conflict_resolutions` are writable only in
  `SETUP` (FR-017).
- Submission requires: a plan; every conflict resolved; no licence shortfall
  (FR-033, FR-039).
- `scheduled_start` and the archive link are writable until `RUNNING`
  (FR-010, FR-022).

### State machine

```text
SETUP ──build preview──▶ PREVIEWING ──ok──▶ SETUP (plan present)
                              └──error──▶ PREVIEW_FAILED ──new archive/credentials──▶ PREVIEWING

SETUP ──submit by owner──────▶ APPROVED            (approved_by = submitter; FR-021)
SETUP ──submit by non-owner──▶ AWAITING_APPROVAL   (owners are messaged; FR-019)
SETUP ──submit, plan requires a second owner──▶ AWAITING_APPROVAL (FR-041)

AWAITING_APPROVAL ──approve (owner, digest matches)──▶ APPROVED
AWAITING_APPROVAL ──decline (owner)──▶ DECLINED       (credentials deleted)

APPROVED ──due, checks pass, slot free──▶ QUEUED ──worker claims──▶ RUNNING
APPROVED ──due, creator no longer permitted or feature off──▶ stays APPROVED, owners told (FR-023)
APPROVED ──due, approver no longer an owner──▶ AWAITING_APPROVAL (approval cleared)

RUNNING ──fingerprint or plan mismatch, nothing written──▶ SETUP (approval cleared; FR-026)
RUNNING ──archive link unusable, nothing written──▶ APPROVED with failure note (approval kept; Story 8 scenario 6)
RUNNING ──success──▶ COMPLETED                        (credentials deleted)
RUNNING ──error──▶ FAILED (is_resumable) ──resume──▶ QUEUED
RUNNING ──error, not resumable──▶ FAILED              (credentials deleted)

SETUP | PREVIEWING | PREVIEW_FAILED | AWAITING_APPROVAL ──cancel (creator or owner)──▶ CANCELLED
APPROVED | QUEUED ──cancel (owner only)──▶ CANCELLED
AWAITING_APPROVAL | APPROVED ──return to setup (creator or owner)──▶ SETUP (approval cleared; FR-017)
```

Terminal states: `COMPLETED`, `DECLINED`, `CANCELLED`, non-resumable
`FAILED`. Entering any of them deletes the credentials, the uploaded archive
and the working directory.

Every transition is made by one function in
`zerver/actions/history_imports.py` that takes a row lock, checks the
current state, writes the audit-log row and sends the client event.

### Plan (preview) structure

Stored in `HistoryImport.plan`; serialized per viewer (research R5).

```text
version
channels[]:
  source_key, source_name, source_privacy, description
  action: create | merge | conflict | excluded
  target_stream_id?            (merge / conflict)
  final_name                   (after de-duplication or "separate" rename)
  conflict?: {kind: privacy_mismatch | private_involved | archived_match
                    | invalid_name | case_duplicate,
              exposure: text key + counts,
              resolution?: merge | separate | exclude}
  new_subscriber_user_keys[]   (people newly subscribed to an existing channel)
  requires_second_owner: bool  (FR-041)
  estimated_messages, retention_warning?
people[]:
  source_key, email_lower, source_role
  action: match | create_active | create_deactivated
  matched_user_id?, deactivated_reason?
role_changes[]:
  source_key, user_id?, current_role?, resulting_role
guest_subscriptions[]:
  user or source_key, channel source_keys[]
direct_messages:
  conversations, with_existing_zulip_messages
estimates:
  messages, files, first_date, last_date
warnings[]:
  duplicate_archive_of_import_id?, licence_shortfall?, topics_with_existing_messages?
```

## New: `HistoryImportObject` (provenance)

Ties everything a run wrote to the import that wrote it (FR-048, FR-066) and
is the idempotency record for resume (FR-062).

| Field | Type | Notes |
|---|---|---|
| `history_import` | FK `HistoryImport`, cascade | |
| `realm` | FK `Realm`, cascade | Denormalized for realm-scoped queries and export. |
| `kind` | small int | `MESSAGE`, `ATTACHMENT`, `USER_CREATED`, `USER_ROLE_RAISED`, `STREAM_CREATED`, `STREAM_MERGED`, `SUBSCRIPTION_ADDED`, `REALM_EMOJI_CREATED`. |
| `source_key` | binary(32) or text | Stable source identifier or digest (research R8). |
| `object_id` | big int | ID of the Zulip row (message, attachment, user, channel, subscription). |
| `extra_data` | JSON, null | For example previous and new role. |

- Unique `(history_import, kind, source_key)`.
- Index `(realm, kind, object_id)` to answer "which import added this".
- No foreign key to `Message`, so message deletion and retention are
  unaffected.

Both new tables are added to the realm data export/import configuration in
`zerver/lib/export.py` (with secrets and working paths excluded) or
explicitly listed as intentionally not exported; the export consistency test
requires one or the other.

## Changed: `Realm`

| Field | Type | Notes |
|---|---|---|
| `can_import_history_group` | FK `UserGroup`, `RESTRICT` | New entry in `REALM_PERMISSION_GROUP_SETTINGS`: default `SystemGroups.ADMINISTRATORS`, `allow_nobody_group=True`, `allow_everyone_group=False`, `allow_internet_group=False`. Owner-only to change. |

Migrations follow the existing three-step pattern for realm group settings
(add nullable, backfill to the Administrators system group, set not null).

## Changed: `AuditLogEventType`

New values in the realm range of `zerver/models/realm_audit_logs.py`:
`HISTORY_IMPORT_CREATED`, `_SUBMITTED`, `_APPROVED`, `_DECLINED`,
`_STARTED`, `_COMPLETED`, `_FAILED`, `_CANCELLED`, `_RETURNED_TO_SETUP`.
`extra_data` holds `history_import_id` and summary counts.

## Existing entities written by a run

| Entity | How | Notes |
|---|---|---|
| `UserProfile` | Shared user-creation core, no onboarding | New accounts only; unusable password. |
| `UserProfile.role` | `do_change_user_role` | Raise only; active matched accounts in the approved plan. |
| `Stream` | `create_stream_if_needed` | New channels only; merged channels untouched. |
| `Subscription` | `bulk_add_subscriptions` | Active accounts; only as listed in the approved plan for existing channels. |
| `DirectMessageGroup`, `Recipient` | `get_or_create_direct_message_group` | |
| `Message` | Bulk insert, allocated IDs ascending by `date_sent` | No `edit_history`. |
| `UserMessage` | Bulk insert | Only where needed for access; `read`, never `mentioned`. |
| `Reaction` | Bulk insert | |
| `Attachment`, `ImageAttachment` | Upload backend + rows | Owner is the sender; quota enforced. |
| `RealmEmoji` | Existing emoji-creation path | Skipped on name clash. |
| `RealmAuditLog` | Via the actions above, plus lifecycle rows | `acting_user` is the creator for run changes. |

Nothing else in the organization is modified: no realm settings, groups,
existing channel settings, existing messages, linkifiers or integrations.
