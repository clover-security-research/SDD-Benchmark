# Data Model: History Import

New models are in `zerver/models/history_imports.py`. Types follow existing conventions. All foreign keys to `Realm` and `HistoryImport` use `CASCADE`; those to `UserProfile` use `SET_NULL`, as in `RealmExport`.

## Changes to existing models

| Model | Change | Notes |
|---|---|---|
| `Realm` | `can_import_history_group` (FK to `UserGroup`, `RESTRICT`) | Added in the usual three migrations: nullable, backfill, non-null |
| `Realm` | `has_imported_history` (bool, `db_default=False`) | Set in the first transaction that writes a message; never unset. Selects sent-time order |
| `Realm` | `first_visible_message_date_sent` (datetime, null) | Research R2 |
| `Message` | index on `(realm, recipient, upper(subject), date_sent desc, id desc)` where `is_channel_message` | Concurrent; subject to gate G1. No new columns |
| `AuditLogEventType` | `HISTORY_IMPORT_CREATED`, `_UPDATED`, `_SUBMITTED`, `_APPROVED`, `_DECLINED`, `_STARTED`, `_COMPLETED`, `_FAILED`, `_CANCELLED` | New 1100 block. `extra_data` has the import ID and counts, never secrets |

## HistoryImport

One attempt to import one source workspace.

| Field | Type | Notes |
|---|---|---|
| `realm`, `import_manager` | FK | |
| `source` | enum | Slack, Mattermost, Teams |
| `status` | enum | see below |
| `status_reason` | short text, null | machine-readable: `capacity`, `archive_unreachable`, `licenses`, `approver_invalid`, `archive_changed`, and failure codes |
| `archive_kind` | enum | upload, link |
| `upload_path_id`, `upload_file_name` | text, null | unguessable path; never an `Attachment` |
| `link_host`, `link_expires_at` | text / datetime, null | the only parts of a link that are displayed |
| `archive_identity` | bytes, null | research R10, part 1 |
| `archive_sample` | JSON, null | sampled entries; never returned by the API |
| `archive_sha256` | bytes, null | full-file hash |
| `source_workspace_id` | text, null | scopes duplicate detection |
| `preview_summary` | JSON, null | counts, date range, warnings |
| `preview_digest` | text, null | what an approval refers to |
| `submitted_at` | datetime, null | |
| `approver`, `approved_at`, `approved_digest` | FK / datetime / text, null | |
| `scheduled_for` | datetime, null | null means as soon as approved |
| `phase`, `progress` | enum / JSON | counts per phase |
| `lease_token`, `lease_expires_at` | UUID / datetime, null | research R5 |
| `completion_summary` | JSON, null | |
| `date_created`, `last_changed`, `started_at`, `finished_at` | datetime | `last_changed` drives 30-day cleanup |

**Constraints**: at most one `running` per realm (partial unique). `approved` and `running` require `approved_digest = preview_digest` (check constraint). `approver` is checked in code instead, because `SET_NULL` may clear it if the account is deleted; a missing approver returns the import to `awaiting_approval`.

### States

```text
setup ──▶ previewing ──▶ setup (preview ready, or preview error)
setup ──submit by non-owner──▶ awaiting_approval ──approve──▶ approved
setup ──submit by owner (confirms preview)──────────────────▶ approved
awaiting_approval ──decline──▶ declined
approved ──due, capacity, all checks pass──▶ running ──▶ completed
running ──error──▶ failed ──resume──▶ running
setup │ awaiting_approval │ approved │ failed ──cancel──▶ cancelled
```

| Event | Effect |
|---|---|
| Link replaced, same identity | status, preview, approval and schedule kept |
| Link or upload replaced, different identity; or exclusions changed | approval cleared → `previewing` |
| Identity differs at run time | approval cleared, nothing written → `previewing`, people notified |
| Approver no longer an active owner, or manager inactive or not permitted | approval cleared → `awaiting_approval`, reason `approver_invalid` |
| Archive unreachable when due | stays `approved`, reason `archive_unreachable` |
| No capacity, or licenses insufficient | stays `approved` with the reason |
| Worker lost | stays `running`; claimable once the lease expires |

- Exclusions can change only before submission. Submitting requires no blocking warning (licenses).
- Non-owners can cancel their own imports until approval; owners until the run starts. A failed import may be cancelled to discard it. Data already written stays.
- Transitions lock the row with `select_for_update`. An action on a row in another state returns that state and changes nothing, so the first valid decision stands.
- `completed`, `cancelled` and `declined` are final and delete secrets, uploads and working data. A `failed` import that can be resumed keeps them for up to 30 days.

## HistoryImportSecret

One-to-one with `HistoryImport`: `encrypted_payload` (bytes), `key_id`. The payload holds the import ID, link and credentials. Excluded from exports. Deleting the row destroys the secrets.

## HistoryImportPerson

One row per source person; the approved ceiling and the run's mapping.

| Field | Notes |
|---|---|
| `source_user_id`, `full_name`, `email` | unique with `history_import` + `source_user_id`; `email` null if made up |
| `kind` | `human`, `bot`, `placeholder` |
| `matched_user` | FK, null |
| `resolved_user` | FK, null; set when run |
| `current_role`, `approved_role` | |
| `active_when_created` | false if inactive in source, not permitted, bot placeholder, or no email |
| `outcome_reason` | for example `deactivated_in_zulip`, `domain_not_allowed`, `role_not_applied` |

**Rules**

- `approved_role` for a matched active account = higher of current and mapped role. For a matched deactivated account it is the current role.
- Bots never match human accounts and never exceed Member.
- Applied role = lower of `approved_role` and the role computed at run time, but never below the account's current role.
- Several source people may share one `matched_user`; their highest mapped role is used.

## HistoryImportChannel

One row per source channel.

| Field | Notes |
|---|---|
| `source_channel_id`, `source_name`, `description`, `is_private`, `is_archived` | |
| `excluded` | |
| `action` | `create`, `merge`, `separate`, `merge_if_confirmed` |
| `reason` | `private_into_public`, `not_confirmed`, `target_archived`, `duplicate_name`, `not_permitted` |
| `target_stream` | FK, null |
| `result_name`, `separate_name` | name used if merged or created, and if kept separate |
| `member_source_ids` | JSON list |
| `merge_confirmed_by` | FK, null |
| `resolved_stream`, `applied_action` | set when run |

**Choosing the action** (match is case-insensitive):

| Matching Zulip channel | Source public | Source private |
|---|---|---|
| none | create public | create private |
| active, public or web-public | merge | separate private |
| active, private | merge if confirmed, otherwise separate public | merge if confirmed, otherwise separate private |
| archived | separate | separate |

- Separate names: `<name> (imported from <Source>)`, then `(2)`, `(3)`…, shortened to `Stream.MAX_NAME_LENGTH`. Source channels that collide with each other are also numbered.
- An archived source channel is created, filled and then archived.
- If the match has changed at run time, the table is applied again, and `merge` is allowed only for the approved `target_stream`. Anything else becomes separate.

## HistoryImportFile

One row per referenced file: `source_file_key`, `url_host`, `redacted_name`, `size`, `status` (`pending`, `stored`, `refused`, `over_quota`, `failed`), `reason`, `path_id`, `visibility` (`public_channel`, `restricted`). Unique on `(history_import, source_file_key)`. No URL is stored. `restricted` files are only counted in reports (FR-066).

## HistoryImportMessage

The durable record (FR-057).

| Field | Notes |
|---|---|
| `id` | bigint |
| `realm`, `history_import` | |
| `message_id` | bigint, unique, **not** a foreign key |
| `source_key` | 16 bytes; unique with `realm` |

## Exports and deletion

- Exported and imported with an organization: `HistoryImport` (without link, upload, identity and lease fields) and `HistoryImportMessage`, with message IDs remapped. Provenance would otherwise be lost when moving servers.
- Listed in `NON_EXPORTED_TABLES`, with reasons: secret, person, channel and file tables.
- Person and channel rows, and rows for stored files, are deleted 30 days after an import ends. Rows for files that were not imported are kept for the import's report.
- Deleting an organization removes everything through `CASCADE`, and also uploads and working directories.

## Entity mapping

| Spec entity | Model |
|---|---|
| History import, Preview, Approval | `HistoryImport` with person and channel rows |
| Archive | archive fields and `HistoryImportSecret` |
| Person mapping / Channel mapping | `HistoryImportPerson` / `HistoryImportChannel` |
| Import record | `HistoryImportMessage` |
| Who can import history | `Realm.can_import_history_group` |
