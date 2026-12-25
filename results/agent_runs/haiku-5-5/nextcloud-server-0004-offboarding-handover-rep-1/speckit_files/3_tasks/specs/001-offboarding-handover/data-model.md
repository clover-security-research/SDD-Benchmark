# Data Model: Offboarding and Handover

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Tables use the `oc_offboarding_` prefix and Nextcloud's `IDBConnection` migrations (`apps/offboarding/lib/Migration/`). Column types are logical; the migration maps them to the database. Identifiers `leaver_uid`, `successor_uid` and `uid` are Nextcloud user IDs. Times are stored in UTC.

Uniqueness that is not portable across all three database engines is enforced in the service layer as well as by an index.

---

## Entity: Offboarding plan (`oc_offboarding_plans`)

One leaver's handover (FR-001).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `leaver_uid` | string(64) | Not null. |
| `successor_uid` | string(64) | Not null. Must be an enabled account other than the leaver (FR-007). |
| `open_leaver_uid` | string(64) null | Set to `leaver_uid` while the plan is open, null once `completed` or `cancelled`. Unique index. Enforces at most one open plan per leaver (FR-004). Null values do not conflict in a unique index on the supported databases. |
| `last_working_day` | date | Not null. |
| `cutoff_at` | datetime (UTC) | Not null. Defaults to 18:00 on the last working day in the instance time zone (FR-002). Equals the save time when the last working day is today or earlier (FR-005). |
| `cutoff_timezone` | string(64) | Instance time zone name, shown next to the cutoff time (Assumptions). |
| `status` | string(16) | One of `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed` (FR-003). |
| `source_type` | string(8) | `manual` or `hr` (FR-001). |
| `connector_id` | bigint null | FK to `oc_offboarding_connectors`. Set when `source_type = hr`. Kept if the connector is deleted (FR-054). |
| `created_by` | string(64) null | Creator user ID. Null for connector-created plans. |
| `created_by_connector_id` | bigint null | Connector that created the plan, if any. Used for the report recipients (FR-039). |
| `message` | string(2000) null | Optional message from the team lead, sent to the leaver (FR-066). |
| `current_step` | string(32) null | Step currently running or failed. |
| `failed_step` | string(32) null | Step that stopped the run (FR-027). |
| `failed_reason` | string(1000) null | Short reason shown to admins. |
| `reminder_sent_at` | datetime null | Set when the 3-day reminder is sent (FR-024). |
| `report_sent_at` | datetime null | Set once the report is sent, so it is not sent twice. |
| `transfer_target` | string(255) null | Path of the transferred folder, recorded once known so a retry reuses it (FR-032). |
| `created_at`, `updated_at` | datetime | |
| `executed_at`, `completed_at` | datetime null | |

**Indexes**: unique on `open_leaver_uid`; index on `(status, cutoff_at)` for the cutoff job; index on `successor_uid` for the preview mount provider.

**Validation rules**
- `successor_uid != leaver_uid`, and the successor is enabled at save time (FR-007).
- `cutoff_at` is editable only while `status` is `scheduled` or `in_handover` (FR-006).
- A plan can be cancelled only while `status` is `scheduled` or `in_handover` (FR-006, spec Edge Cases on cancellation after cutoff).
- `status` moves only along: `scheduled` → `in_handover` → `executing` → `completed` or `failed`; `failed` → `executing` on retry; `scheduled` or `in_handover` → `cancelled`. Every other transition is refused.
- Status `scheduled` applies while the last working day is in the future; `in_handover` from the start of the last working day until cutoff (spec Assumptions, Status meaning).

**Relationships**: 1 plan → many steps, personal folder marks, notes, and HR events (through `plan_id` on the event).

---

## Entity: Cutoff step run (`oc_offboarding_steps`)

One row per cutoff step per plan, recording whether it completed (FR-026, FR-027).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `plan_id` | bigint | FK to plans. |
| `step` | string(32) | One of `disable_account`, `delete_personal`, `transfer_files`, `recreate_shares`, `incoming_shares`, `handover_roles`, `out_of_office`, `report`. Order is fixed by FR-026. |
| `status` | string(16) | `pending`, `done`, `failed`, `skipped`. |
| `attempts` | int | Incremented on each run. |
| `result` | json | Counts and details for the report, for example files moved, shares skipped, the reason for a skip. |
| `error` | string(1000) null | Last error, set when `failed`. |
| `updated_at` | datetime | |

**Unique**: `(plan_id, step)`.

**Rules**: A step with `status = done` or `skipped` is not run again on retry (FR-027). A `failed` step is retried from the start of that step, and each step is written to be safe to repeat (FR-028).

---

## Entity: Personal folder mark (`oc_offboarding_personal_marks`)

The leaver's marking of one folder as Personal (FR-022).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `plan_id` | bigint | FK to plans. Marks are discarded when the plan is cancelled (spec Edge Cases). |
| `file_id` | bigint | File ID of the folder in the leaver's home storage. |
| `marked_at` | datetime | |

**Unique**: `(plan_id, file_id)`.

**Rules**: Only the leaver can create or delete a mark (FR-011). Marking a folder that is nested inside another marked folder is allowed; only the marked folders are deleted and their nested content goes with them. A folder nested in a non-marked folder is handed over with its parent (User Story 4, AS 3). The mark is removed when the leaver unmarks the folder before cutoff (User Story 4, AS 2).

---

## Entity: Handover note (`oc_offboarding_notes`)

A short text the leaver attaches to a folder for the successor (FR-019, FR-025).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `plan_id` | bigint | FK to plans. |
| `file_id` | bigint | Folder in the leaver's home storage. Must not be a Personal folder (FR-025). |
| `text` | string(2000) | Not null, max 2,000 characters (Assumptions, Notes visibility). |
| `updated_at` | datetime | |

**Unique**: `(plan_id, file_id)`: one note per folder.

**Visibility**: Readable by the leaver and the successor only (FR-010, Assumptions). Team leads, offboarding admins and instance admins never receive the text.

---

## Entity: HR connector (`oc_offboarding_connectors`)

A named link to one HR system (FR-049).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `name` | string(255) | Not null. |
| `hr_product` | string(255) | Not null. Used in the *From HR (<product>)* label (User Story 7). |
| `field_mapping` | json | Maps HR fields to `leaver.email`, `last_working_day`, `successor.email`, and callback. |
| `default_callback_url` | string(2048) null | Used when an event has no callback address (FR-055). |
| `state` | string(8) | `setup`, `live`, `paused` (FR-050 to FR-053). |
| `secret_encrypted` | text | Encrypted with `ICrypto`; shown once at creation and on rotation (FR-049, FR-053). Never returned by the API after creation. |
| `secret_rotated_at` | datetime null | |
| `live_since` | datetime null | Set when the first valid signature arrives (FR-051). |
| `created_by` | string(64) | Instance admin or offboarding admin (FR-049). |
| `created_at`, `updated_at` | datetime | |

**State transitions**
- `setup` → `live`: first event with a valid signature (FR-051). Irreversible except by pausing.
- `live` → `paused` and `setup` → `paused`: pausing refuses new events with `503` and keeps callbacks running (FR-052).
- `paused` → `live`: resumes events. The state `setup` is not re-entered once the connector is live.
- Deletion is allowed from any state and does not delete plans (FR-054).

---

## Entity: HR event (`oc_offboarding_hr_events`)

A received event from a connector (spec Key Entities).

| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint PK | |
| `connector_id` | bigint | FK to connectors. |
| `event_id` | string(128) | Not null. Unique with `connector_id` (FR-042). |
| `event_type` | string(32) | `leaver.created`, `leaver.updated`, `leaver.cancelled` (FR-041). |
| `payload` | json | Raw payload, shown in the delivery log (FR-061). |
| `signature_valid` | bool | False for unsigned events accepted in Setup, which are shown as unverified (FR-050). |
| `processing_status` | string(16) | `processed`, `unmatched`, `refused`. |
| `reason` | string(500) null | Reason for `unmatched`, `refused`, or refused cutoff changes (spec Edge Cases). |
| `plan_id` | bigint null | Plan created or changed by this event (FR-046). |
| `callback_url` | string(2048) null | Event's callback address; the connector default is used if null (FR-055). |
| `callback_state` | string(16) null | `pending`, `delivered`, `failed` (failed after 24 hours). |
| `callback_attempts` | int | |
| `callback_first_attempt_at` | datetime null | Starts the 24-hour window (FR-056). |
| `callback_next_attempt_at` | datetime null | Used by the retry job. |
| `last_callback_at` | datetime null | |
| `last_callback_http_status` | int null | |
| `last_callback_body` | string(2048) null | First 2 KB of the response (FR-058). |
| `received_at` | datetime | Used for the 5-minute timestamp rule (FR-047). |

**Unique**: `(connector_id, event_id)`. A duplicate `event_id` is acknowledged with `200` and no change, whatever its body (FR-042, Edge Cases).

**Rules**
- A `leaver.updated` event with no open plan for the leaver is stored as `unmatched` and is not retried (FR-044, Assumptions).
- Leaver and successor are matched by primary email, case-insensitively, against all accounts including disabled ones. No match, or more than one, stores the event as `unmatched` (FR-043).
- A change to a plan in `executing`, `completed` or `failed` is refused and the reason is recorded (FR-045, spec Edge Cases).

---

## Derived views (no table)

- **Handover preview**: the successor's mount is derived from plans where `successor_uid` equals the user and `status` is `scheduled` or `in_handover` (research R-08).
- **Personal folder summary** (FR-010): count and total size of marked folders, computed from `oc_offboarding_personal_marks` and the leaver's filecache. Folder names and contents are never returned to anyone but the leaver.
- **Handover report** (FR-040): assembled from `oc_offboarding_steps.result` at the end of cutoff. The PDF is generated on request from the same data.
