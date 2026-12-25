# Data Model: Offboarding and Handover

Tables use the `offboarding_` prefix and are created by `apps/offboarding/lib/Migration`. Timestamps are integer unix seconds.

## offboarding_plans (Offboarding Plan)
| Field | Type | Notes |
|---|---|---|
| id | bigint PK | |
| leaver_uid | string(64) | indexed |
| successor_uid | string(64) | |
| last_working_day | date string `YYYY-MM-DD` | |
| cutoff_time | string `HH:MM` | default from settings |
| cutoff_at | bigint | resolved instant in instance time zone; indexed for the tick job |
| status | string | `scheduled`, `in_handover`, `executing`, `completed`, `cancelled`, `failed` |
| open_key | string, nullable, **unique** | equals `leaver_uid` while status is open (`scheduled`, `in_handover`, `executing`, `failed`), NULL otherwise. The unique index enforces one open plan per leaver under concurrency (FR-003). |
| source | string | `manual` or `connector:<id>` |
| connector_id | bigint nullable | |
| creator_uid | string nullable | NULL for connectors |
| message | text nullable | message to the leaver |
| current_step | smallint | 0 to 8 |
| retry_count | smallint | |
| reminder_sent | bool | 3-day reminder sent once |
| created_at, updated_at, started_at, finished_at | bigint | |

**Transitions**: `scheduled` (saved, future) and `in_handover` (preview active; the two are displayed as one phase once the preview is live) → `executing` (atomic compare-and-set) → `completed` or `failed`; `failed` → `executing` on retry; `scheduled`/`in_handover` → `cancelled`. Edits are allowed only before `executing`.

**Validation**: successor enabled, not the leaver, and not the leaver of an open plan naming the leaver as successor; leaver exists and is not deleted; a past or current last working day triggers immediate cutoff.

## offboarding_steps (step results)
plan_id, step_no (1 to 8), status (`pending`, `done`, `failed`, `skipped`), result (JSON: counts, sizes, messages), attempts, started_at, finished_at. Unique on (plan_id, step_no).

## offboarding_personal (Personal Folder Mark)
id, plan_id, file_id (bigint, the folder's file id), created_at. Unique on (plan_id, file_id). Path and name are never copied to other tables or logs. Nested marks are allowed. Count and size are computed from the file cache.

## offboarding_notes (Handover Note)
id, plan_id, file_id, text, updated_at. Unique on (plan_id, file_id). A note on a personal folder is deleted with the mark.

## offboarding_preview_shares
id, plan_id, share_id (the share created by the successor on a preview item), relative_path, handled (bool). Used to carry shares over at cutoff (FR-015).

## offboarding_connectors (HR Connector)
id, name, product, field_mapping (JSON), secret (ICrypto-encrypted), state (`setup`, `live`, `paused`), default_callback_url, callback_hosts (JSON list), creator_uid, created_at, updated_at. The URL token is the connector `uuid` (random, unique).

**Transitions**: `setup` → `live` on the first correctly signed event; `live` ⇄ `paused`; a paused connector that was never Live returns to `setup`. Secret rotation never changes state.

## offboarding_hr_events (HR Event)
id, connector_id, event_id (string), type (`created`, `updated`, `cancelled`, or raw unknown), payload (text, raw body), signature_valid (bool), status (`received`, `processed`, `unmatched`, `duplicate`, `rejected`), reason (string), plan_id nullable, callback_url nullable, last_callback_at, last_callback_status, last_callback_excerpt (max 2 KB), next_retry_at, callback_attempts, received_at. Unique on (connector_id, event_id) for processed events (idempotency, FR-032). The newest 500 per connector are kept.

## offboarding_reports (Handover Report)
id, plan_id (unique), data (JSON per-step outcomes: files count/size, shares, incoming shares, groups, group-admin assignments, skipped items, personal count/size, retries, notification failures), created_at. The PDF is rendered on demand.

## App config keys
`team_leads_can_start` (default `yes`), `default_cutoff_time` (`18:00`), `ooo_template`, `offboarding_admin_group`, `callback_allowlist` (JSON list of hosts).

## Relationships
Plan 1—N Steps, Personal marks, Notes, Preview shares; Plan 0..1 Report; Connector 1—N Events; Event 0..1 Plan.
