# Data Model: History Import

Implemented in `zerver/models/history_imports.py` (+ one column on `Realm`). All ids are Django `AutoField`s unless stated.

## RealmHistoryImport

One import of one source archive into one realm (Key Entity "History import").

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm, CASCADE | |
| `source` | smallint enum | `SLACK=1`, `MATTERMOST=2`, `MICROSOFT_TEAMS=3` |
| `status` | smallint enum | see state machine |
| `created_by` | FK UserProfile, SET_NULL | the import manager |
| `approved_by` | FK UserProfile, null, SET_NULL | owner who approved/declined |
| `decision_time` | datetime, null | approval/decline time |
| `date_created`, `date_submitted`, `date_started`, `date_completed` | datetime | `date_started`/`date_completed` null until reached |
| `scheduled_start` | datetime, null | null with `start_when_approved=true` |
| `start_when_approved` | bool | "Start as soon as approved" |
| `needs_new_schedule` | bool | set when approval arrives after `scheduled_start` (R8) |
| `archive_kind` | smallint | `UPLOAD=1`, `LINK=2` |
| `archive_path` | text, null | upload path (uploads only); deleted at terminal state |
| `archive_url` | text, null | https link; may embed credentials → never serialized unmasked; logs/audit use scheme+host+path only |
| `archive_fingerprint` | char(64), null | sha256 per research R5 |
| `credentials_ciphertext` | binary, null | AES-GCM (R6); nulled at any terminal state |
| `source_identifier` | text, null | duplicate detection (R13) |
| `excluded_channels` | JSON list[str] | source channel ids/names excluded (FR-008) |
| `confirm_duplicate` | bool | explicit confirmation of duplicate import |
| `preview` | JSON, null | structure in contracts/rest-api.md ("Preview object") |
| `preview_built_at` | datetime, null | |
| `phase` | smallint, null | `DOWNLOADING_ARCHIVE`, `CONVERTING`, `DOWNLOADING_FILES`, `WRITING` |
| `progress` | JSON | per-phase counts `{done,total}` |
| `batches_completed` | int, default 0 | checkpoint, committed with each batch (FR-025) |
| `summary` | JSON, null | completion summary (contracts/rest-api.md "Summary object") |
| `failure_reason` | text, null | sanitized |
| `queue_position` | computed | not stored; computed from `approved` rows ordered by start eligibility |

Indexes: `(realm, status)`; partial index on `status IN (approved, running)` for the dispatcher; `(status, date_created)` for 30-day expiry (FR-013).

Constraints: at most one `RUNNING` per realm (partial unique index on `realm` where `status='running'`); server-wide limit of 2 enforced by the dispatcher under row locks.

### State machine

```text
setup ──submit archive/creds ok──▶ previewing ──preview built──▶ ready (awaiting_submission)
   ▲ error: stays in setup/previewing with an error message (correctable without a new import)
ready ──submit by owner──▶ approved
ready ──submit by non-owner──▶ awaiting_approval ──approve(owner)──▶ approved
                                              └──decline(owner)──▶ declined (terminal)
approved ──scheduled time/capacity──▶ running ──▶ completed (terminal)
                                         └──────▶ failed (retry: manager or owner → approved/resume from batches_completed)
setup|ready|awaiting_approval|approved ──cancel──▶ cancelled (terminal)
any non-terminal unsubmitted/unapproved older than 30 days ──expiry──▶ cancelled
approved ──Update link with different fingerprint──▶ previewing (approval cleared)
```

Status values required by the spec's entity list: setup, previewing, awaiting approval, approved, running, completed, failed, cancelled, declined; the extra internal value `ready` represents "preview available, not yet submitted" (the spec's preview step before submission). Running imports cannot be cancelled by users (FR-012). On every terminal state: delete archive blob, temp dirs, and credentials (FR-002, FR-013).

Validation rules:
- `archive_url` must be `https`; query strings masked in UI, omitted from logs/audit (FR-006).
- `scheduled_start` must be in the future when set by a user.
- `excluded_channels` may only be changed while status ∈ {setup, ready, approved (owner/manager until run)}; changing after approval keeps approval (excluding strictly reduces scope).
- Only owners may approve/decline/cancel others' imports; managers update only their own (permission matrix, enforced in `actions/history_imports.py`).
- Credentials required per source: Slack bot token, Teams Graph credentials, Mattermost none; validated at setup (FR-002).

## HistoryImportMessageIdMap

Created by R1 (id displacement). Lets existing permalinks and API anchors resolve after existing messages receive new ids.

| Field | Type | Notes |
|---|---|---|
| `realm` | FK Realm, CASCADE | |
| `history_import` | FK RealmHistoryImport, CASCADE | |
| `old_message_id` | bigint, indexed with `realm` | unique per realm (a message may be displaced by later imports; chain collapsed on write) |
| `new_message_id` | bigint | |

## Realm (existing) — new column

`can_import_history_group`: FK `NamedUserGroup`-backed `UserGroup`, default system group *Administrators*; owners always allowed regardless (spec FR-035). Registered in `Realm.REALM_PERMISSION_GROUP_SETTINGS`.

## Realm audit log (existing) — new event types

`HISTORY_IMPORT_CREATED, _SUBMITTED, _APPROVED, _DECLINED, _STARTED, _COMPLETED, _FAILED, _CANCELLED` with `extra_data={"history_import_id": id, …counts}` (FR-033). Account/role/subscription changes use existing event types with `acting_user=None` and `extra_data["history_import_id"]` (FR-017).

## Transient (not persisted) structures

- **Person mapping**: `source_user_id → (existing user id | new account spec) + role decision + status decision + reason code`.
- **Channel mapping**: `source_channel → (existing stream id | create spec) + merge|separate_private reason + subscriber decisions`.
- **Conversation mapping** (DMs): `frozenset(user ids) → existing Recipient | to create`.
Built by `matching.py`; serialized into `preview` and recomputed at run start.

## Preview object (JSON in `preview`)

`channels_to_create[]`, `channels_to_merge[] {source_name, target_name, target_id}`, `private_channels_kept_separate[]`, `people {matched, new_active, new_deactivated, placeholders}`, `role_changes[] {user, from, to}`, `new_owners_or_admins[]`, `private_merge_unsubscribed_members {channel, count}`, `messages_estimated`, `files_to_download`, `date_range {start,end}`, `displaced_existing_messages` (R1), `retention_warnings[]`, `duplicate_of`, `new_active_accounts` (seat impact), `warnings[]`.

## Summary object (JSON in `summary`)

`channels {created, merged}`, `accounts {created, matched}`, `messages_imported`, `files_imported`, `files_failed[] {url_without_query, reason}`, `skipped[] {kind, detail}` (invalid timestamps, unresolved authors), `role_changes`, `placeholders_created`, `phase_timings`.
