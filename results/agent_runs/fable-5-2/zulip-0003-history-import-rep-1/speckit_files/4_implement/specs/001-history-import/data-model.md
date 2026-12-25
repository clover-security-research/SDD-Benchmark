# Phase 1 Data Model: History Import into an Existing Organization

**Feature**: `001-history-import` | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

New tables live in `zerver/models/history_imports.py`. One field is added to
`Realm`. No existing table other than `Realm` changes shape; in particular
`Message` gets no new column (research R6).

## Schema changes

### `Realm.can_import_history_group` (new field)

| Field | Type | Notes |
|-------|------|-------|
| `can_import_history_group` | FK → `UserGroup`, `on_delete=RESTRICT` | Declared in `Realm.REALM_PERMISSION_GROUP_SETTINGS` with `allow_nobody_group=True`, `allow_everyone_group=False`, `allow_internet_group=False`, `default_group_name=SystemGroups.ADMINISTRATORS`. |

Migrations follow the three-step pattern used for earlier realm group
settings, so that the previous release's code keeps working against the new
schema (`docs/subsystems/schema-migrations.md`): add the column nullable;
backfill every realm to its `role:administrators` group; make it non-null.

### `HistoryImport` (new)

One attempt to bring a source workspace into one organization.

| Field | Type | Notes |
|-------|------|-------|
| `id` | auto | The identifier used in URLs, audit log and provenance. |
| `realm` | FK → `Realm`, CASCADE | Every query filters on this. |
| `source` | small int | `SLACK`, `MATTERMOST`, `MICROSOFT_TEAMS`. |
| `status` | small int | See state machine below. Indexed with `realm`. |
| `creator` | FK → `UserProfile`, SET_NULL, nullable | The import manager. |
| `approver` | FK → `UserProfile`, SET_NULL, nullable | Set on approval; cleared when approval is withdrawn. |
| `archive_kind` | small int | `UPLOAD` or `LINK`. |
| `archive_upload_path_id` | text, nullable | Storage path of an uploaded archive; cleared on deletion. |
| `archive_link_host` | text, nullable | Host of the link, shown to import managers. |
| `encrypted_archive_link` | text, nullable | Full link, encrypted (R12). |
| `encrypted_credentials` | text, nullable | Source credentials as encrypted JSON (R12). Never serialised. |
| `excluded_source_channel_ids` | JSON list | Frozen at submission. |
| `start_when_approved` | bool | True for "as soon as approved". |
| `scheduled_start` | datetime, nullable | Required when `start_when_approved` is false; must be in the future when set. |
| `plan` | JSON, nullable | Current plan (see below). |
| `approved_effects_digest` | char(64), nullable | Digest the approver agreed to (R8). |
| `sensitive_decisions` | JSON | Selected sensitive-change keys; empty means none applied. |
| `phase` | small int, nullable | `DOWNLOADING_ARCHIVE`, `CONVERTING`, `DOWNLOADING_FILES`, `WRITING`. |
| `progress` | JSON | Counts per phase. |
| `summary` | JSON, nullable | Completion summary (FR-054). |
| `failure_code` | text, nullable | Coarse machine-readable reason. |
| `failure_phase` | small int, nullable | |
| `date_created`, `date_submitted`, `date_approved`, `date_started`, `date_finished` | datetime | Nullable except `date_created`. |
| `last_progress` | datetime | Heartbeat; drives stuck-run detection and idle expiry. |

Constraints and indexes:

- Partial unique constraint on `realm` where `status = RUNNING` (one run per
  organization, FR-052).
- Check constraint: `approved_effects_digest` is non-null when status is
  `APPROVED`, `RUNNING` or `COMPLETED`. `approver` is not part of the
  constraint because it uses SET_NULL when an account is deleted; the
  run-start check is what guarantees the approver is still an active owner,
  and the audit log keeps the approver's identity.
- Index on (`status`, `scheduled_start`) for the scheduling loop.

Validation rules:

- `source` credentials must have the shape that source needs (Slack: bot
  token; Teams: Graph credentials; Mattermost: none) (FR-007).
- A link must be `https`, have no user-info part, and must not name the
  server itself (FR-008, R10).
- An upload must be within `MAX_WEB_DATA_IMPORT_SIZE_MB` (FR-008).
- `excluded_source_channel_ids` may change only in `PREVIEW_READY`
  (FR-020).
- `encrypted_credentials`, `encrypted_archive_link` and
  `archive_upload_path_id` are null in every final state (FR-011).

### `HistoryImportObject` (new)

Provenance: what an import created (FR-045), and the idempotency key for
retries (FR-051).

| Field | Type | Notes |
|-------|------|-------|
| `history_import` | FK → `HistoryImport`, CASCADE | |
| `object_type` | small int | `MESSAGE`, `USER`, `CHANNEL`, `SUBSCRIPTION`, `DIRECT_MESSAGE_GROUP`, `ATTACHMENT`, `REALM_EMOJI`, `ROLE_CHANGE`. |
| `object_id` | big int | ID of the Zulip object. Not a foreign key, so deleting a message later does not need this table. |
| `source_key` | text | Stable identifier from the source (for example `C024BE91L:1355517523.000005`). |

Constraints and indexes: unique (`history_import`, `object_type`,
`source_key`); index (`object_type`, `object_id`) for "was this message
imported, and by which import".

### `RealmAuditLog` (new event types only)

`HISTORY_IMPORT_CREATED`, `_SUBMITTED`, `_APPROVED`, `_DECLINED`,
`_LINK_UPDATED`, `_SCHEDULE_CHANGED`, `_STARTED`, `_COMPLETED`, `_FAILED`,
`_CANCELLED`, `_RETURNED_FOR_APPROVAL`. `extra_data` holds
`history_import_id`, summary counts and, for approval, the selected
sensitive-change keys. It never holds credentials or link query strings.
Existing `USER_CREATED`, `USER_ROLE_CHANGED` and `SUBSCRIPTION_CREATED` rows
written by a run carry `extra_data["history_import_id"]` and the approver as
`acting_user`.

## Status state machine

```text
SETUP ──preview job──▶ PREVIEWING ──▶ PREVIEW_READY ──submit (non-owner)──▶ AWAITING_APPROVAL
                           │                │                                   │        │
                           ▼                └──submit (owner) ─────────────┐   approve  decline
                     PREVIEW_FAILED                                        ▼     ▼        ▼
                                                                         APPROVED      DECLINED
                                                                            │
                                                     run-start checks pass  │  checks fail
                                                                            ▼      └──▶ AWAITING_APPROVAL (new plan)
                                                                         RUNNING
                                                                        │       │
                                                                        ▼       ▼
                                                                   COMPLETED  FAILED ──retry──▶ RUNNING
CANCELLED: from any state before RUNNING (creator before approval; owner until the run starts)
```

| Transition | Who | Preconditions |
|------------|-----|---------------|
| create → `SETUP` | Import manager | Feature enabled for the realm. |
| `SETUP` → `PREVIEWING` | System | Archive supplied. |
| `PREVIEWING` → `PREVIEW_READY` / `PREVIEW_FAILED` | System | |
| edit exclusions | Creator, owner | `PREVIEW_READY`; plan is rebuilt. |
| `PREVIEW_READY` → `AWAITING_APPROVAL` | Creator (non-owner), owner | No blocking plan issues (ambiguous emails, licence shortfall). |
| `PREVIEW_READY` → `APPROVED` | Owner submitting | Same, plus the approval rules below. |
| `AWAITING_APPROVAL` → `APPROVED` | Owner | Digest sent by the client equals the current plan's digest; every selected sensitive change exists in the plan and the owner is entitled to select it; licence headroom is sufficient. Performed once under a row lock. |
| `AWAITING_APPROVAL` → `DECLINED` | Owner | |
| change schedule / update link | Creator, owner | Any state before `RUNNING`; approval is kept. |
| `APPROVED` → `RUNNING` | System | Due; approver is still an active owner; creator is still active and still an import manager; a server and realm run slot is free; the plan rebuilt from the obtained archive matches the approved digest and volume tolerance. |
| `APPROVED` → `AWAITING_APPROVAL` | System | Any of the run-start checks about people or effects fails; `approver` and `approved_effects_digest` are cleared. |
| `RUNNING` → `COMPLETED` / `FAILED` | System | |
| `FAILED` → `RUNNING` (retry) | Creator, owner | Failure happened after approval and credentials are still held; all run-start checks are applied again. |
| → `CANCELLED` | Creator before approval; owner until `RUNNING` | |

Final states: `COMPLETED`, `CANCELLED`, `DECLINED`, `PREVIEW_FAILED`, and
`FAILED` once retry is no longer possible. Entering a final state deletes
credentials, the link and any uploaded archive.

## Plan (stored in `HistoryImport.plan`)

A versioned JSON document produced by `build_import_plan`. It is the
"Preview" entity of the spec and the input to the loader.

| Part | Contents | Covered by effects digest |
|------|----------|---------------------------|
| `people` | Per export person: source ID, source-provided email, name, source role, source status, is-bot; outcome `matched` (Zulip user ID) or `new`; for new accounts, `active` or `deactivated` with reason; mapped role and the role that will be applied. | Yes |
| `channels` | Per source channel: source ID, name, privacy, excluded flag; outcome `create`, `merge` (Zulip channel ID) or `create_separately` with the adjusted name and reason code; collision class under FR-036. | Yes |
| `subscriptions` | Per target channel: user references to subscribe; and people not subscribed, with reason. | Yes |
| `direct_message_conversations` | Sorted participant sets, stored as salted hashes. | Yes |
| `sensitive_changes` | Itemised list, each with a stable key: `role_elevation:<source person>`, `elevated_new_account:<source person>`, `channel_merge:<source channel>`; current and proposed values; for merges, how many people gain access or who will be able to read the history. | Yes (the list and the selected keys) |
| `volume` | Estimated messages, files, date range, count of pre-existing conversations that will receive messages. | No (tolerance check) |
| `checks` | Licence headroom, ambiguous or duplicate emails, overlap with a completed import, archive fingerprint (source workspace ID, people and channel counts). | Blocking issues prevent submission |

Rules encoded by the plan builder:

- **Matching** (FR-028): source-provided real email equals an existing
  account's `delivery_email` ignoring case; the account is in the realm, is
  not a bot, not a mirror dummy and not a system account. One export person
  matching several accounts, or several export people sharing an email
  ambiguously, is a blocking issue.
- **Existing accounts** (FR-029, FR-030): activation status is never an
  output of the plan. `applied_role` equals the current role unless the
  mapped role is higher and the elevation's key is selected. Deactivated
  matched accounts get no subscriptions and no role change.
- **New accounts** (FR-031, FR-032): `applied_role` is the mapped role capped
  at Member unless the elevated-account key is selected. Deactivated when
  the source says deactivated or deleted, when there is no real email, or
  when the realm's email restrictions or reserved-address rules reject it.
- **Role mapping** (FR-030): the table in the spec, implemented once in
  `zerver/lib/history_import/roles.py`, independent of the converters' own
  mappings.
- **Channels** (FR-034 to FR-037): name comparison ignores case and
  considers only active (non-archived) channels. Public into public (not
  web-public) merges. Every other collision defaults to `create_separately`
  and yields a `channel_merge` sensitive change. For an existing private
  channel, the item carries no detail about that channel.
- **Subscriptions** (FR-038): current source members whose accounts are (or
  will be) active. In a merge, guests not already subscribed, and anyone for
  a private channel, are subscribed only when that merge's key is selected;
  otherwise they are listed as not subscribed.

## Serialisation by viewer

The stored plan is complete; what the API returns depends on the caller
(FR-011, FR-019):

| Data | Creator | Other import manager | Owner |
|------|---------|----------------------|-------|
| Credentials | Never | Never | Never |
| Archive link | Full | Host only | Full |
| Existing accounts' email addresses | Only if the caller may see that user's email under the realm's email visibility rules | Same | Same |
| Private channel named in a collision | "Name is taken" | Same | Channel identity and access counts only if the owner already has content access to it |
| Direct-message participants, message content | Never | Never | Never |

## Server settings (not database)

| Setting | Default | Purpose |
|---------|---------|---------|
| `HISTORY_IMPORT_ENABLED` | `False` (Cloud: `True`) | FR-006. |
| `HISTORY_IMPORT_BETA_REALMS` | `[]` | Per-organization enablement during rollout. |
| `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` | `2` | FR-052. |
| `HISTORY_IMPORT_FILE_DOWNLOAD_CONCURRENCY` | `8` | Parallel file downloads per run. |
| `HISTORY_IMPORT_MAX_ARCHIVE_SIZE_GB` | `150` | Cap for linked archives (FR-049). |
| `HISTORY_IMPORT_IDLE_EXPIRY_DAYS` | `30` | FR-011. |
| `HISTORY_IMPORT_EXTRA_CREDENTIAL_HOSTS` | `{}` | Extra hosts that may receive a source's credentials (FR-014). |
| secret `history_import_secrets_key` | generated | Key for R12. |

Existing settings reused: `MAX_WEB_DATA_IMPORT_SIZE_MB` (upload limit),
`IMPORT_TMPFILE_DIRECTORY` (working area), and `[http_proxy]` in
`zulip.conf` (outgoing request rules).
