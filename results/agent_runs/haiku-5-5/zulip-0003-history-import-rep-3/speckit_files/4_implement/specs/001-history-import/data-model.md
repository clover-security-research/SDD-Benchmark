# Data Model: History Import into an Existing Organization

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Model names follow Zulip's Django conventions (`zerver/models/`). Field types are
indicative; the migration picks the final types and indexes. Entities come from the spec's
Key Entities section, plus the tables the research requires for resumability and audit.

## HistoryImport (new)

One import of one source workspace into one organization.

| Field | Notes |
|-------|-------|
| `realm` | FK to Realm. Every query is scoped to it. |
| `source` | `slack`, `mattermost` or `microsoft_teams`. |
| `created_by` | FK to UserProfile, the import manager. |
| `approved_by` | FK to UserProfile, nullable. Set for approve and decline. |
| `status` | One of the statuses below. |
| `archive_upload` | Reference to an uploaded file, or null when `archive_link` is used. |
| `archive_link` | https URL, or null when uploaded. Replaceable before the run starts (FR-006). Not stored after completion. |
| `source_credentials` | Encrypted bytes, nullable. Deleted when the run completes, fails or is cancelled (FR-007). |
| `excluded_source_channel_ids` | Set when the preview is confirmed. Frozen at approval (FR-016). |
| `preview` | JSON summary used by the UI and by owners' notifications (FR-009). |
| `scheduled_start` | Nullable. Null means "as soon as approved" (FR-014). |
| `approved_at`, `started_at`, `completed_at` | Timestamps, nullable. |
| `checkpoint` | Last committed source position, JSON. Used to resume (FR-044). |
| `completion_summary` | JSON with counts and the list of failed files and reasons (FR-041). |
| `progress` | JSON with the current phase and its counts, read by the settings page (FR-040; contracts/history-import-endpoints.md). Not in the original field list; added for the GET contract. |
| `previous_import` | FK to an earlier HistoryImport of the same source in this organization, nullable. Set for the duplicate flag (FR-011). |
| `date_created` | Timestamp. |

### Status values and transitions (FR-012 to FR-018)

```text
setup ─► previewing ─► awaiting_approval ─► approved ─► queued ─► running ─► completed
   │          │               │                │          │          │
   │          │               ├─► declined     │          │          ├─► failed ─► running (owner restart, FR-044)
   │          │               │                ├─► cancelled      │
   │          │               └─► cancelled    │                   
   │          │                                                    
   ▼          ▼                                                    
 cancelled  cancelled (manager, before approval)
```

Rules:

- An import started by an owner skips `awaiting_approval` and goes to `approved` (FR-013).
- `declined` and `cancelled` are terminal and never run (FR-017).
- `cancelled` before a run is allowed for the import manager before approval and for owners
  after approval. Cancelling a `running` import is refused (spec edge case).
- Changing `scheduled_start` or `archive_link` is allowed while `awaiting_approval`,
  `approved` or `queued`. It is refused from `running` on (FR-006, FR-016, spec edge case).
- Changing `excluded_source_channel_ids` is allowed only in `setup`, `previewing` and
  `awaiting_approval`. It is refused after approval (FR-016).
- `failed` may be restarted by an owner, which returns the import to `running` from its
  checkpoint without a new approval (FR-044).
- `queued` means approved but waiting for one of the two run slots (FR-046).

## HistoryImportPersonMapping (new)

One source person mapped to one account, or to a new account to be created at run time
(FR-019, FR-020).

| Field | Notes |
|-------|-------|
| `history_import` | FK to HistoryImport. |
| `source_user_id` | Identifier from the export. Unique together with `history_import`. |
| `source_email` | Nullable. Used for matching. |
| `source_role` | As exported, for the summary. |
| `source_deactivated` | Boolean, from the export. |
| `mapped_role` | Zulip role from the role table (FR-024). |
| `matched_user` | FK to UserProfile, nullable. Set when matched by `delivery_email` (FR-019). |
| `match_status` | `matched`, `new`, `conflict` (two accounts or two source people share one address), or `no_email` (placeholder attribution). |

Validation:

- `match_status = conflict` blocks nothing silently; the preview reports it and the import does
  not attribute messages to an arbitrary account (spec edge case).
- For `matched` accounts the run applies the higher of the current and mapped role and never
  lowers it (FR-021). It does not change the account's name, avatar, time zone or settings
  (FR-022). It does not change the account's active status (FR-023).
- For `new` accounts the run creates the account without a password, with the mapped role, and
  with `is_active = False` when `source_deactivated` is true (FR-020, FR-023). No invitation is
  sent.

## HistoryImportChannelMapping (new)

One source channel mapped to one Zulip channel (FR-025, FR-026).

| Field | Notes |
|-------|-------|
| `history_import` | FK to HistoryImport. |
| `source_channel_id` | Identifier from the export. Unique together with `history_import`. |
| `source_name` | For display. |
| `target_stream` | FK to Stream, nullable until created. |
| `action` | `create` (new channel with the source name, description and privacy), `merge` (existing channel matched ignoring case), or `excluded` (FR-010). |
| `target_privacy` | Snapshot of the target's privacy, shown in the preview (spec edge case). |

Validation:

- `merge` keeps the target's privacy, history visibility, permissions, folder and description
  (FR-026).
- `excluded` produces no channel, message, file or subscription (FR-010).

## HistoryImportFileDownload (new)

One record per distinct source file URL in one import (research R5, FR-036, FR-039). It exists
so a restarted run neither downloads a file twice nor duplicates an upload.

| Field | Notes |
|-------|-------|
| `history_import` | FK to HistoryImport. |
| `source_url` | Unique together with `history_import`. |
| `attachment` | FK to the stored upload, nullable until success. |
| `status` | `downloaded`, `failed`. |
| `failure_reason` | Nullable. Listed in the completion summary (FR-039). |
| `http_status` | Nullable. Recorded in run logs (FR-048). |

## Existing models extended

### Realm (new group setting)

- `can_import_history_group`: FK to UserGroup, default the Administrators system group (FR-002).
  Only organization owners may change it. The setting is exposed through the realm settings API,
  so an API changelog entry is required (see `contracts/`).

### RealmAuditLog event types (new values in AuditLogEventType)

Lifecycle events from FR-047: created, submitted, approved, declined, started, completed,
failed, cancelled. Each records the import id, summary counts, and for approve and decline the
approving owner. The next free ids are assigned at implementation time after checking the enum.

## Server settings (not database)

| Setting | Default | Purpose |
|---------|---------|---------|
| `HISTORY_IMPORT_ENABLED` | `False` | Enables the feature (FR-045). Cloud sets `True`. |
| `HISTORY_IMPORT_ALLOWED_REALM_STRING_IDS` | `[]` | Per-organization rollout list (research R8). |
| `HISTORY_IMPORT_MAX_CONCURRENT_RUNS` | `2` | Concurrency cap (FR-046). |

## Relationships

```text
Realm 1 ── * HistoryImport 1 ── * HistoryImportPersonMapping ── 0..1 UserProfile (matched)
                     │
                     ├── * HistoryImportChannelMapping ── 0..1 Stream (target)
                     └── * HistoryImportFileDownload ── 0..1 Attachment
HistoryImport 0..1 ── 0..1 HistoryImport (previous_import, same source and realm)
```

## Data that is not stored

- Archive contents are never stored in full (FR-005). Only the preview summary, mapping rows
  and the checkpoint are kept.
- Message bodies from the export are written to Zulip messages during the run and are not kept
  in the import tables.
- Source credentials are removed at the end of the run (FR-007).
