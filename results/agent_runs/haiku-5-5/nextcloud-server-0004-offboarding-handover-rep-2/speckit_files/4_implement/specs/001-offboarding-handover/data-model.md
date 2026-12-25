# Data Model: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables use the `oc_offboarding_` prefix and are created by migrations in `apps/offboarding/lib/Migration/`. Entities map to `OCP\AppFramework\Db\Entity` classes with `#[Column]` attributes, following the `apps/files/lib/Db/TransferOwnership.php` pattern. Column types use `OCP\DB\Schema\ColumnType`.

## Entities

### Offboarding plan (`oc_offboarding_plans`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK, auto | Plan ID returned by the API |
| `leaver_uid` | string(64), not null | Account being offboarded |
| `successor_uid` | string(64), not null | Must be enabled and not equal to `leaver_uid` (FR-007) |
| `last_working_day` | date, not null | Interpreted in the instance time zone |
| `cutoff_at` | datetime (UTC), not null | Set from `last_working_day` plus the configured cutoff time (default 18:00). Stored in UTC, rendered in instance time zone (FR-004) |
| `status` | string(16), not null | One of `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed` (FR-002) |
| `source` | string(16), not null | `manual` or `connector` (FR-001) |
| `connector_id` | bigint, nullable | Set when `source = connector` |
| `created_by` | string(64), nullable | Creator user (for manual plans). Null when a connector created the plan |
| `created_by_connector` | bigint, nullable | Connector that created the plan (FR-001 "a user or a connector") |
| `current_step` | string(32), nullable | Step name currently run or last failed (FR-023) |
| `failure_message` | string(1024), nullable | Shown with `failed` status |
| `message_to_leaver` | string(2000), nullable | Optional message from the creator |
| `cutoff_confirmed_by` | string(64), nullable | Instance admin who confirmed the cutoff of a plan from a connector in Setup. Cleared when the plan changes |
| `created_at`, `updated_at` | datetime (UTC) | |
| `cancelled_at`, `completed_at` | datetime (UTC), nullable | |

**Constraints**
- Unique open plan per leaver (FR-003): a partial unique rule cannot be expressed portably, so the service enforces it inside a transaction with a row lock on the leaver, and an index on `(leaver_uid, status)` supports the lookup. Open statuses are `scheduled`, `in_handover`, `executing`, `failed`.
- `successor_uid != leaver_uid` (FR-007, edge case). Enforced in the service and checked on every save, including edits.

**State transitions**

```text
scheduled ──(cutoff time passed)──▶ executing ──(all steps ok)──▶ completed
    │                                  │
    │                                  └──(step fails)──▶ failed ──(admin retry)──▶ executing
    │
    ├──(cancel, before cutoff starts)──▶ cancelled
    └──(successor/date edited)──▶ scheduled
in_handover: set when the leaver or successor first sees the plan (informational, see FR-005)
```

- Decision on the two pre-cutoff statuses: `scheduled` is the status from save while the last working day is in the future (US1 acceptance scenario 1). `in_handover` is set by the timed job once the date reaches the last working day and cutoff has not started. The handover preview is available in both statuses (FR-005, FR-010). The spec does not define the trigger for `in_handover` more precisely; this is recorded here as a decision to confirm.
- A plan whose `last_working_day` is today or earlier is saved with `cutoff_at` set to now, so the next TimedJob run picks it up (FR-005, US3 scenario 10).
- `cancelled` and `completed` are terminal. Edits are refused once `executing`, `completed` or `cancelled` (FR-006).

### Cutoff step (`oc_offboarding_steps`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, FK → plans.id, on delete cascade | |
| `name` | string(32), not null | Ordered step key (below) |
| `position` | smallint, not null | Order in the run (FR-022) |
| `status` | string(16), not null | `pending`, `running`, `done`, `failed` |
| `attempts` | smallint, default 0 | Shown in the report (FR-034, US6 scenario 2) |
| `started_at`, `finished_at` | datetime (UTC), nullable | |
| `result` | json (text), nullable | Counts for the report, e.g. `{"files_moved": 1234, "bytes": 5678}` |
| `error_message` | string(1024), nullable | |

Unique on `(plan_id, name)`.

Ordered step keys (FR-022): `disable_leaver`, `remote_wipe`, `delete_personal`, `transfer_files`, `recreate_shares`, `handle_incoming`, `hand_over_roles`, `set_out_of_office`, `send_report`.

### Step checkpoint item (`oc_offboarding_step_items`)

Records each unit of work so a retry does not repeat it (FR-023, SC-006, edge case "does not move the same files twice").

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, FK | |
| `step` | string(32) | Step key |
| `item_key` | string(255) | Stable key: file ID for transfer and deletion, old share ID for share re-creation, incoming share ID for incoming handling, group ID for role handover |
| `result_key` | string(255), nullable | New share ID, target folder ID, etc. |
| `done_at` | datetime (UTC) | |

Unique on `(plan_id, step, item_key)`.

### Personal folder mark (`oc_offboarding_personal`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, FK | |
| `file_id` | bigint, not null | The marked folder in the leaver's Files (FR-016) |
| `marked_at` | datetime (UTC) | Spec: "with the time it was marked" |
| `size` | bigint, nullable | Cached total size, updated at cutoff and when shown (FR-018) |

Unique on `(plan_id, file_id)`. Items inside a marked folder are personal because membership is checked by walking the folder's ancestors (FR-016 "items inside a personal folder are personal"), not by storing each child. The walk uses file path ancestry from the file cache, not a stored child list.

### Handover note (`oc_offboarding_notes`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, FK | |
| `file_id` | bigint, not null | Folder the note belongs to (FR-021) |
| `note` | string(500), not null | Short text |
| `updated_at` | datetime (UTC) | |

Unique on `(plan_id, file_id)`. Shown in the preview sidebar (FR-014).

### Share mapping (`oc_offboarding_share_map`)

Stored as step items (`recreate_shares`), so no separate table is needed. The old share ID is the `item_key`, the new share ID is `result_key`. Listed here for completeness because FR-025 depends on it.

### HR connector (`oc_offboarding_connectors`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `name` | string(128), not null | |
| `product` | string(64), nullable | Free text label |
| `state` | string(16), not null | `setup`, `live`, `paused` (FR-040 to FR-042) |
| `secret_encrypted` | text, not null | Encrypted with `ICrypto` (FR-043) |
| `field_mapping` | json (text), nullable | Mapping of HR field names to event fields |
| `default_callback_url` | string(2048), nullable | FR-044 |
| `created_at`, `updated_at` | datetime (UTC) | |

Secret rotation keeps the connector `live` and replaces `secret_encrypted` (FR-042). Events signed with the old secret that are not yet processed are rejected, and the HR system re-sends them (spec edge case). No previous secret is kept.

### HR event (`oc_offboarding_events`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `connector_id` | bigint, FK | |
| `event_id` | string(128), not null | From the HR system. Unique with `connector_id` (FR-036) |
| `type` | string(32), not null | `leaver.created`, `leaver.updated`, `leaver.cancelled`, or `test` for test events |
| `raw_payload` | text, not null | Exact body as received (used for audit and delivery log) |
| `signature_valid` | boolean | |
| `status` | string(16), not null | `received`, `processed`, `unmatched`, `duplicate`, `refused` |
| `plan_id` | bigint, nullable | Plan affected |
| `is_test` | boolean, default false | Test events are marked (US8 scenario 3) |
| `received_at` | datetime (UTC) | |
| `callback_url` | string(2048), nullable | Callback URL chosen by the rules in research.md R15 |
| `callback_status` | string(16), nullable | `pending`, `delivered`, `retrying`, `given_up` |
| `callback_attempts` | smallint, default 0 | |
| `callback_next_at` | datetime (UTC), nullable | |
| `last_callback_at` | datetime (UTC), nullable | |
| `last_callback_http_status` | smallint, nullable | |
| `last_callback_body` | string(2048), nullable | First 2 KB of response body (FR-046) |

Unique on `(connector_id, event_id)`. Delivery log shows the most recent 500 per connector (FR-049): the query orders by `received_at` and limits to 500, and older rows are pruned by a timed job.

### Callback attempt schedule

Retries follow FR-045: 1, 5, 15 and 60 minutes, then hourly, stopping 24 hours after the first attempt. The schedule is computed from `callback_attempts` and `received_at`, not stored as separate rows. After 24 hours, `callback_status` becomes `given_up` and the plan is not affected (spec edge case).

### Handover report (`oc_offboarding_reports`)

| Column | Type | Notes |
|---|---|---|
| `id` | bigint, PK | |
| `plan_id` | bigint, FK, unique | One report per plan |
| `body` | json (text), not null | Counts: files moved (count and bytes), shares re-created, incoming handled, groups and admin roles handed over, personal folders deleted (count and bytes), `admin_group_not_handed_over` flag, retried steps with attempt counts (FR-034) |
| `created_at` | datetime (UTC) | |

The report is generated once, when `send_report` runs. Counts come from step results, so the report matches the transferred items (SC-009).

## Relationships

- Plan 1 ── N Steps, Step items, Personal marks, Notes, Report (1).
- Connector 1 ── N Events. Event N ── 0..1 Plan (the plan an event created or changed).
- Plan N ── 1 Connector (when `source = connector`).

## Validation rules (from the spec)

| Rule | Where enforced | Spec |
|---|---|---|
| Leaver and successor are accounts | Service, on save and on edit | FR-007 |
| Successor is enabled and not the leaver | Service, on save and on edit | FR-007, edge case |
| Only one open plan per leaver; a new start updates it | Service, in a transaction | FR-003 |
| Cutoff default 18:00 in instance time zone | Service, using app config default | FR-004 |
| Edits and cancel allowed only before cutoff starts | Service, status check | FR-006 |
| Permission check before any change is saved | Controller and service, first call | FR-008 |
| Email matches exactly one account per role, else `unmatched` | Connector service | FR-037 |
| Personal folders visible only as count and size to non-leavers | Controller response shaping | FR-018 |
| Successor preview is read-only | Storage mask on the mount | FR-012 |
