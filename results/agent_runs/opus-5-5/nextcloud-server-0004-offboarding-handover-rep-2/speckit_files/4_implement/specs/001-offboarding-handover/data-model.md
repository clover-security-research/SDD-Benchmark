# Data Model: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All tables are created by one migration `apps/offboarding/lib/Migration/Version1000Date2027…php` using `ISchemaWrapper`. Table names are ≤ 27 characters and index names ≤ 27 characters (Oracle). Times are UTC Unix epochs (`BIGINT`) unless noted. Each table has an `Entity` + `QBMapper` in `lib/Db/`. UIDs are `STRING(64)`.

```text
offboarding_plans 1 ──< offboarding_steps
                  1 ──< offboarding_personal
                  1 ──< offboarding_notes
                  1 ──< offboarding_preview_shares
                  1 ──< offboarding_share_snap
                  1 ──< offboarding_incoming
                  * >── 0..1 offboarding_connectors (source)
offboarding_connectors 1 ──< offboarding_hr_events >── 0..1 offboarding_plans
```

---

## 1. Offboarding plan: `offboarding_plans`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | BIGINT autoincrement | no | PK |
| `leaver_uid` | STRING(64) | no | |
| `open_leaver_uid` | STRING(64) | yes | = `leaver_uid` while open, else NULL. **UNIQUE** `offb_plan_open_leaver` (FR-003, R-02) |
| `successor_uid` | STRING(64) | no | |
| `last_working_day` | STRING(10) | no | `YYYY-MM-DD` (instance time zone) |
| `cutoff_at` | BIGINT | no | UTC epoch; default = last day 18:00 instance TZ (FR-001) |
| `status` | STRING(16) | no | `scheduled\|in_handover\|executing\|completed\|cancelled\|failed` |
| `source_type` | STRING(16) | no | `manual\|connector` |
| `source_connector_id` | BIGINT | yes | FK → connectors.id (set NULL on connector delete; plan keeps `source_label`) |
| `source_label` | STRING(128) | yes | e.g. `SuccessFactors` (display "From HR (SuccessFactors)") |
| `creator_type` | STRING(16) | no | `user\|connector` |
| `creator_uid` | STRING(64) | yes | when `creator_type=user` |
| `creator_role` | STRING(16) | no | `admin\|offboarding_admin\|delegated_admin\|team_lead\|connector`, snapshot used for role-handover scope (FR-033) |
| `message` | TEXT | yes | creator's message to leaver, ≤ 2,000 chars |
| `current_step` | SMALLINT | yes | 1–8 while executing/failed |
| `failure_reason` | TEXT | yes | localisable code + details |
| `last_event_id` | BIGINT | yes | FK → hr_events.id of the event that last created/updated it (callback target, FR-048) |
| `reminder_sent_at` | BIGINT | yes | 3-day reminder (FR-027) |
| `preview_opened_at` | BIGINT | yes | telemetry (FR-060) |
| `heartbeat_at` | BIGINT | yes | updated by CutoffJob; crash recovery (R-10) |
| `closed_by` | STRING(64) | yes | admin who closed a failed plan |
| `created_at` / `updated_at` | BIGINT | no | |
| `cutoff_started_at` / `completed_at` / `closed_at` | BIGINT | yes | |

Indexes: `offb_plan_status_cutoff (status, cutoff_at)` (scheduler), `offb_plan_successor (successor_uid, status)` (mount provider), `offb_plan_leaver (leaver_uid)`.

**Validation** (in `PlanService`, after `PlanAuthorizer`):
- `leaver_uid` exists. The actor ≠ leaver (FR-012).
- `successor_uid` exists, is enabled, and ≠ leaver (FR-006).
- `last_working_day` is a valid date. `cutoff_at ≤ now` requires `confirmImmediate` for manual creators (FR-004).
- `message` is ≤ 2,000 chars, plain text.
- Edits are only allowed in `scheduled|in_handover` (FR-005).

**State transitions**

```text
            save                notify+preview             cutoff_at ≤ now (scheduler, conditional UPDATE)
  (new) ───────────► scheduled ───────────────► in_handover ─────────────────────────────► executing
                         │ cancel                  │ cancel / leaver deleted                    │  │
                         ▼                         ▼                                           │  │ all 8 steps done
                     cancelled ◄────────────── cancelled                                       │  ▼
                         ▲                                                    step error       │ completed
                         │ close (admin)                                ┌──────────────────────┘
                         └──────────────────────────────────── failed ◄┘
                                                                  │ retry (admin / offboarding admin)
                                                                  └──────────► executing (resume at current_step)
```

`open_leaver_uid` is cleared on entering `completed` or `cancelled`.

## 2. Step outcome: `offboarding_steps`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `plan_id` | BIGINT | FK |
| `step` | SMALLINT | 1 disable · 2 personal · 3 files · 4 shares · 5 incoming · 6 roles · 7 ooo · 8 report |
| `status` | STRING(16) | `pending\|running\|done\|failed` |
| `attempts` | INT | incremented each start; >1 ⇒ "needed a retry" in report |
| `progress` | TEXT (JSON) | step-specific resume cursor (e.g. `{"snapOffset":1200}`) |
| `result` | TEXT (JSON) | counters for the report (see §8) |
| `error` | TEXT | last error |
| `started_at` / `finished_at` | BIGINT | |

UNIQUE `offb_step_plan_step (plan_id, step)`.

## 3. Personal mark: `offboarding_personal`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `plan_id` | BIGINT | FK |
| `file_id` | BIGINT | folder file ID in leaver home storage |
| `marked_at` | BIGINT | |

UNIQUE `offb_pers_plan_file (plan_id, file_id)`.
**Validation** (R-11): the actor is the leaver, the plan is open and not executing, the node is a folder in the leaver's home mount, not the root, and not inside a share, external storage or team folder. Names and paths are never stored, so the path is resolved at read time for the leaver only (FR-025).

## 4. Handover note: `offboarding_notes`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `plan_id` | BIGINT | FK |
| `file_id` | BIGINT | folder file ID (preserved through the preview and the transfer) |
| `note` | TEXT | plain text, 1–2,000 chars (FR-029) |
| `updated_at` | BIGINT | |

UNIQUE `offb_note_plan_file (plan_id, file_id)`. Removing a note deletes the row. A note cannot be written on a personal folder or inside one. Readers: the leaver (own plan) and the successor (any plan state except `cancelled`) (FR-021).

## 5. Preview share: `offboarding_preview_shares`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `plan_id` | BIGINT | |
| `share_id` | STRING(64) | `IShare::getFullId()` |
| `successor_uid` | STRING(64) | successor at creation time |

On cancel or successor change, the shares are deleted. At cutoff they are kept and re-homed by step 4 (FR-020).

## 6. Outgoing share snapshot: `offboarding_share_snap`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `plan_id` | BIGINT | |
| `share_id` | STRING(64) | full ID |
| `share_type` | SMALLINT | for report counters |
| `suffix` | TEXT | path relative to the leaver's `files/` (from `collectOutgoingShares`) |
| `done` | SMALLINT | 0/1 |
| `error` | TEXT | per-share failure (reported, not fatal unless all fail) |

Written at the start of step 3, before files move, and consumed by step 4 (R-03).

## 7. Incoming share decision: `offboarding_incoming`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `plan_id` | BIGINT | |
| `share_id` | STRING(64) | original incoming share |
| `sharer_uid` | STRING(64) | |
| `file_id` | BIGINT | shared node |
| `permissions` | INT | the leaver's former permissions |
| `action` | STRING(16) | `moved\|notified\|reshared\|dismissed\|failed` |
| `resolved_at` | BIGINT | |

Groupmate rule: sharer and leaver share ≥ 1 group (`IGroupManager::getUserGroupIds` intersection) → `moved`. Otherwise the share is `notified`, and the *Re-share* action (sharer only, checked server-side) creates a `TYPE_USER` share to the successor with `permissions` (FR-032).

## 8. Handover report (derived, not stored)

Built by `ReportBuilder` from `offboarding_steps.result`:

| Field | Source step |
|---|---|
| `filesMoved {count, bytes}`, `targetFolder` | 3 |
| `sharesRecreated {total, byType{user,group,email,remote,link,…}, failed}` | 4 |
| `incoming {moved, notified}` | 5 |
| `groups {handedOver[], groupAdminHandedOver[], notHandedOver[{gid, reason: admin\|delegated_admin\|needs_administrator\|readonly_backend}]}` | 6 |
| `personalDeleted {count, bytes}` | 2 |
| `retriedSteps[]` | steps with `attempts > 1` |
| `outOfOffice {set: bool}` | 7 |

Group IDs and display names are shown to the report recipients (creator, successor, offboarding admins for HR plans). Personal folders only appear as count and bytes (FR-025).

## 9. HR connector: `offboarding_connectors`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `token` | STRING(32) | random URL identifier, UNIQUE `offb_conn_token` (FR-039) |
| `name` | STRING(128) | |
| `product` | STRING(32) | `successfactors\|workday\|personio\|bamboohr\|generic` |
| `field_mapping` | TEXT (JSON) | JSON-Pointer mapping + `typeValues` (R-16) |
| `secret_enc` | TEXT | `ICrypto::encrypt(secret)` (FR-038) |
| `state` | STRING(8) | `setup\|live\|paused` |
| `paused_from` | STRING(8) | state to restore on resume (`setup\|live`) |
| `default_callback_url` | TEXT | yes/null |
| `permitted_hosts` | TEXT (JSON array) | default callback host auto-included (FR-049) |
| `allow_internal` | SMALLINT | 0/1 |
| `created_by` | STRING(64) | |
| `created_at` / `updated_at` / `secret_rotated_at` | BIGINT | |

**State transitions**: `setup` → (first validly signed event) → `live`. `setup|live` → pause → `paused` → resume → previous state. Rotating the secret keeps the state (FR-043). Delete removes the row and its events, and plans keep `source_label`.

## 10. HR event: `offboarding_hr_events`

| Column | Type | Notes |
|---|---|---|
| `id` | BIGINT PK | |
| `connector_id` | BIGINT | FK |
| `event_id` | STRING(128) | from payload; UNIQUE `offb_evt_conn_event (connector_id, event_id)` (FR-044). Events whose ID cannot be extracted are stored with a generated `invalid:<uuid>` ID and status `rejected` |
| `type` | STRING(24) | `leaver.created\|leaver.updated\|leaver.cancelled\|unknown` |
| `payload` | TEXT | raw body (max 64 KB; larger → 413, not stored) |
| `signature_valid` | SMALLINT | 0/1 |
| `dry_run` | SMALLINT | 1 for unsigned Setup events and admin test events |
| `status` | STRING(16) | `received\|processed\|unmatched\|duplicate\|rejected\|needs_review` (FR-052) |
| `match_result` | TEXT (JSON) | `{leaver: matched\|none\|multiple, successor: …}` (no UIDs for dry runs shown outside admins) |
| `plan_id` | BIGINT | nullable |
| `callback_url` | TEXT | from payload, nullable |
| `cb_first_attempt_at` / `cb_last_attempt_at` / `cb_next_attempt_at` | BIGINT | nullable (FR-050) |
| `cb_last_http_status` | INT | nullable; 0 = network error, -1 = blocked |
| `cb_last_response` | STRING(2048) | first 2 KB, admin log only (FR-051) |
| `cb_attempts` | INT | |
| `source_ip` | STRING(45) | |
| `received_at` | BIGINT | |

Index `offb_evt_conn_recv (connector_id, received_at)`. `DeliveryLogCleanupJob` keeps the newest 500 per connector. Rows linked to an open plan whose callbacks are still pending are never removed.

Duplicates are not stored as new rows. The response is `200 {"status":"OK","duplicate":true}`, and a `duplicate` counter on the original row is incremented. FR-052's *duplicate* status covers the case where a later event repeats an ID whose original was already purged by retention.

**Status transitions**: `received` → `processed` | `unmatched` | `needs_review` | `rejected`. `needs_review` → (instance admin confirm) → `processed`, or (admin reject) → `rejected`.

## 11. Settings (`IAppConfig`, app `offboarding`)

| Key | Type | Default | Spec |
|---|---|---|---|
| `team_leads_enabled` | bool | `true` | FR-055 |
| `default_cutoff_time` | string `HH:MM` | `18:00` | FR-055 |
| `ooo_template` | string | `{name} has left {organisation}. Please contact {successor}.` (l10n) | FR-055 |
| `cutoff_time_budget` | int seconds | `1200` | R-10 (hidden) |

Offboarding admin delegation is stored by the core `AuthorizedGroup` mechanism for `OCA\Offboarding\Settings\Admin` (FR-054).

## Role resolution (computed, `PlanAuthorizer`)

| Role | Check |
|---|---|
| Instance admin | `IGroupManager::isAdmin(uid)` |
| Offboarding admin | `AuthorizedGroupMapper::findAllClassesForUser(user)` contains `OCA\Offboarding\Settings\Admin` |
| Delegated account admin | `IGroupManager::isDelegatedAdmin(uid)` |
| Team lead | `ISubAdmin::isUserAccessible(actor, leaver)` **and** `team_leads_enabled` **and** leaver not admin/delegated admin |

The permission matrix is in [contracts/ocs-api.md](./contracts/ocs-api.md#permission-matrix).
