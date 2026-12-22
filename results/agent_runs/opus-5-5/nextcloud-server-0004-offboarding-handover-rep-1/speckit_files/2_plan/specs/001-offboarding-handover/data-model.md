# Data Model: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All tables are created by one migration `apps/offboarding/lib/Migration/Version1000Date20261212000000.php` (`SimpleMigrationStep`). Table names are prefixed by the instance prefix (`oc_` by default) and stay at or under 27 characters. Entities are `OCP\AppFramework\Db\Entity` subclasses with `QBMapper` mappers in `apps/offboarding/lib/Db/`. Times are stored as `INTEGER` Unix seconds (UTC), dates as `STRING(10)` `YYYY-MM-DD`, and time-of-day values as `STRING(5)` `HH:MM` in the instance time zone (`IConfig` system value `default_timezone`, falling back to UTC).

---

## offboarding_plans → `Db\Plan`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK; the plan ID used in APIs, callbacks and occ |
| leaver_uid | STRING(64) | no | Index |
| open_leaver_uid | STRING(64) | yes | = `leaver_uid` while open, NULL when `completed`/`cancelled`. **Unique index** (FR-003) |
| successor_uid | STRING(64) | no | Index (mount provider lookup) |
| last_working_day | STRING(10) | no | `YYYY-MM-DD` |
| cutoff_time | STRING(5) | no | `HH:MM`, defaults to app config `default_cutoff_time` |
| cutoff_at | BIGINT | no | Unix time computed from day + time in the instance time zone. Index (scheduler) |
| status | STRING(16) | no | `scheduled` \| `in_handover` \| `executing` \| `completed` \| `cancelled` \| `failed` |
| source_type | STRING(16) | no | `manual` \| `connector` |
| connector_id | BIGINT | yes | FK → `offboarding_connectors.id` when `source_type = connector`. Set NULL if the connector is deleted (the plan label keeps `source_label`) |
| source_label | STRING(255) | yes | e.g. product name used for "From HR (<product>)" |
| creator_type | STRING(16) | no | `user` \| `connector` |
| creator_uid | STRING(64) | yes | User who created it (NULL for connector) |
| scope_uid | STRING(64) | yes | Team lead whose group scope limits role handover (FR-034). Set when the creator or last editor acted *only* as team lead, cleared when the last editor was an admin, offboarding admin or delegated admin |
| message | TEXT | yes | Message for the leaver, max 2000 chars, plain text |
| current_step | SMALLINT | yes | 1–8 while executing or failed |
| run_token | STRING(32) | yes | Claim token of the active run (FR-028) |
| heartbeat_at | BIGINT | yes | Last progress of the active run (crash recovery) |
| cutoff_started_at | BIGINT | yes | Set when first claimed. After this, edits and cancel are refused |
| completed_at | BIGINT | yes | |
| preview_mount_name | STRING(255) | yes | Name chosen for the preview folder (with collision suffix) |
| preview_opened_at | BIGINT | yes | First time the successor listed the preview (telemetry) |
| personal_reminder_sent_at | BIGINT | yes | FR-023 deduplication |
| successor_unavailable_notified_at | BIGINT | yes | Edge Case deduplication |
| hr_event_ids | TEXT (JSON list) | yes | HR event IDs linked to this plan. Survives log pruning (idempotency, polling) |
| created_at / updated_at | BIGINT | no | |

**Validation**

- `leaver_uid` exists. `successor_uid` exists, is enabled, and ≠ `leaver_uid` (FR-006).
- The successor must not be the leaver of a `completed` plan (that account is disabled; this is covered by the "enabled" check).
- A team lead cannot be the leaver (FR-008). A team lead may be the successor.
- `last_working_day` is a valid date. `cutoff_time` matches `^([01]\d|2[0-3]):[0-5]\d$`.
- `message` is at most 2000 characters and is stored and rendered as plain text.
- An encryption warning is returned (not an error) when server-side encryption is on and the successor has never logged in (Edge Cases).

**State transitions**

```text
            save (successor available)
  (new) ───────────────────────────────► in_handover ◄──────────────┐
    │                                      │    ▲   │                │ successor fixed
    │ save (successor unavailable)          │    │   │ successor     │
    └──────────────► scheduled ─────────────┼────┘   │ unavailable   │
                         │ ▲                │        ▼               │
                         │ └────────────────┼──── scheduled ─────────┘
                         │                  │ cutoff_at ≤ now (scheduler claim)
           cancel        │                  ▼
  cancelled ◄────────────┴───────────── executing ───all steps done──► completed
     ▲                                     │  ▲
     │ cancel (before cutoff only)          │  │ retry (admin/offboarding admin)
     └───── in_handover                     ▼  │
                                          failed
```

- `cancel` and edits are allowed only from `scheduled`/`in_handover` (`cutoff_started_at IS NULL`).
- `failed → executing` happens only through retry. `failed` is still "open" (FR-003), so a new save for the same leaver is refused because cutoff has started.
- Every transition writes `updated_at`, emits an audit entry, and, for connector plans, enqueues a callback row.

## offboarding_plan_steps → `Db\PlanStep`

One row per plan and step. The rows are created when cutoff starts.

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK |
| plan_id | BIGINT | no | Unique `(plan_id, step)` |
| step | SMALLINT | no | 1 disable · 2 personal · 3 files · 4 outgoing_shares · 5 incoming_shares · 6 roles · 7 out_of_office · 8 report |
| status | STRING(16) | no | `pending` \| `running` \| `done` \| `failed` |
| attempts | SMALLINT | no | Incremented on each start. `> 1` means "needed a retry" (FR-036) |
| error | TEXT | yes | Admin-readable reason, with no file names for HR callbacks (see `message` filtering in contracts) |
| state | TEXT (JSON) | yes | Resume data, e.g. step 3's collected outgoing share IDs, transfer target path, processed counters |
| started_at / finished_at | BIGINT | yes | |

## offboarding_personal → `Db\PersonalMark`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK |
| plan_id | BIGINT | no | Unique `(plan_id, file_id)` |
| file_id | BIGINT | no | Folder file ID in the leaver's home storage. It follows moves and renames |
| marked_at | BIGINT | no | |

Rules: only the leaver can create or delete marks, only before cutoff starts, and only for an owned folder in the home storage that is not the root (FR-021). Count and size for others are computed over marks with no marked ancestor (Edge Cases).

## offboarding_hidden_trash → `Db\HiddenTrashItem`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK |
| plan_id | BIGINT | no | |
| file_id | BIGINT | no | File ID of a node deleted while it was at or below a personal folder. Unique `(plan_id, file_id)` |
| deleted_at | BIGINT | no | |

Used to keep items deleted while marked hidden from the preview's deleted files (Edge Cases), and to find what step 2 must purge.

## offboarding_notes → `Db\Note`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK |
| plan_id | BIGINT | no | Unique `(plan_id, file_id)` |
| file_id | BIGINT | no | Folder the note is attached to. Must be visible in the preview (not personal) |
| content | TEXT | no | Plain text, at most 10 000 chars |
| created_at / updated_at | BIGINT | no | |

## offboarding_preview_shares → `Db\PreviewShare`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK |
| plan_id | BIGINT | no | Index |
| successor_uid | STRING(64) | no | Successor at the time the share was made |
| share_id | STRING(64) | no | Full share ID (`ocinternal:<id>`) |
| created_at | BIGINT | no | |

Deleted together with the shares when the plan is cancelled or the successor changes. Dropped (shares kept) after cutoff step 4.

## offboarding_reshare_req → `Db\ReshareRequest`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK, used in the notification action |
| plan_id | BIGINT | no | |
| sharer_uid | STRING(64) | no | Only this user may act on the request |
| successor_uid | STRING(64) | no | |
| file_id | BIGINT | no | |
| permissions | INTEGER | no | Original share permissions |
| status | STRING(16) | no | `pending` \| `done` \| `dismissed` |
| created_at / resolved_at | BIGINT | — | |

## offboarding_reports → `Db\Report`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK |
| plan_id | BIGINT | no | Unique |
| data | TEXT (JSON) | no | See schema below |
| created_at / updated_at | BIGINT | no | Updated when a retry completes |

Report JSON (counts, sizes and group IDs only, never file names, FR-036):

```json
{
  "files": {"count": 0, "size": 0},
  "shares_recreated": {"user": 0, "group": 0, "email": 0, "remote": 0, "link": 0},
  "incoming": {"moved": 0, "sharers_notified": 0},
  "groups": {
    "handed_over": ["gid"],
    "subadmin_handed_over": ["gid"],
    "not_handed_over": [{"group": "gid", "kind": "member|subadmin", "reason": "admin_rights|outside_scope|backend_readonly"}]
  },
  "leaver_was_admin": false,
  "personal": {"count": 0, "size": 0, "shares_deleted": 0},
  "not_owned": {"mounts": 0},
  "retried_steps": [3]
}
```

## offboarding_connectors → `Db\Connector`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK (internal only) |
| public_id | STRING(32) | no | Non-guessable connector identifier in URLs. Unique |
| name | STRING(255) | no | |
| product | STRING(32) | no | `generic` \| `personio` \| `bamboohr` \| `hibob` |
| field_mapping | TEXT (JSON) | no | Canonical field → JSON pointer |
| secret_enc | TEXT | no | `ICrypto::encrypt` output. Never returned after creation or rotation |
| state | STRING(16) | no | `setup` \| `live` \| `paused` |
| default_callback_url | STRING(2000) | yes | Host must be in `allowed_hosts` |
| allowed_hosts | TEXT (JSON list) | no | Exact host names (lowercase, optional `:port`) |
| allow_local | BOOLEAN | no | Default false (FR-047) |
| created_by | STRING(64) | no | |
| created_at / updated_at | BIGINT | no | |

**Validation**: `name` is 1–255 chars. `allowed_hosts` entries are valid host names or IPs without scheme or path. `default_callback_url` is `https://` (or `http://` only with `allow_local`) and its host is in `allowed_hosts`. `field_mapping` values are valid JSON pointers for all required canonical fields (`event_id`, `type`, `employee_email`, `last_working_day`, `successor_email`; `callback_url` is optional).

**State transitions**: `setup → live` on the first valid signature. `live → paused` and `paused → live` by admin. Delete removes the row and its event and callback rows; plans keep `source_label`. Rotation changes `secret_enc` only.

## offboarding_hr_events → `Db\HrEvent`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK |
| connector_id | BIGINT | no | Index |
| hr_event_id | STRING(255) | yes | NULL for samples or rejected entries without a parsable ID. Unique `(connector_id, hr_event_id)` |
| type | STRING(32) | yes | `leaver.created` \| `leaver.updated` \| `leaver.cancelled` \| `test` |
| payload | TEXT | yes | Raw body (max 64 KB) for `received`/`processed`/`unmatched`/`duplicate`/`sample`. NULL for `rejected` |
| signature_result | STRING(16) | no | `valid` \| `missing` \| `invalid` \| `stale_timestamp` |
| status | STRING(16) | no | `received` \| `processed` \| `unmatched` \| `duplicate` \| `sample` \| `rejected` |
| reason | STRING(255) | yes | e.g. `no_match`, `ambiguous`, `protected_account`, `successor_disabled`, `cutoff_started`, `callback_host_not_allowed`, `timestamp_out_of_range` |
| plan_id | BIGINT | yes | |
| callback_url | STRING(2000) | yes | URL from the event if allowed |
| last_cb_at | BIGINT | yes | |
| last_cb_status | INTEGER | yes | HTTP status, 0 for network error |
| last_cb_excerpt | TEXT | yes | First 2048 bytes of the response. Admin delivery log only |
| received_at | BIGINT | no | Index `(connector_id, received_at)` |

The log holds at most 500 rows per connector (R17).

## offboarding_callbacks → `Db\Callback`

| Column | Type | Null | Notes |
|---|---|---|---|
| id | BIGINT autoincrement | no | PK |
| connector_id | BIGINT | no | |
| hr_event_row_id | BIGINT | yes | Links the last-attempt fields back to the delivery log |
| url | STRING(2000) | no | Resolved target (event URL if allowed, else default) |
| payload | TEXT (JSON) | no | `{event_id, plan_id, status, step, message}` with no user content |
| status | STRING(16) | no | `pending` \| `delivered` \| `gave_up` |
| attempts | SMALLINT | no | |
| first_attempt_at | BIGINT | yes | |
| next_attempt_at | BIGINT | no | Index (dispatcher) |

## App config (`IAppConfig`, app `offboarding`, lazy = false)

| Key | Type | Default | Notes |
|---|---|---|---|
| team_leads_enabled | bool | true | FR-052 |
| default_cutoff_time | string | `18:00` | FR-002 |
| ooo_template | string | `{name} has left {organisation}. Please contact {successor}.` | FR-052. Placeholders are replaced with plain text |

Keys are declared in a `ConfigLexicon` (`IConfigLexicon`) so types and defaults are enforced.

## Relationships

```text
Plan 1 ─── * PlanStep
Plan 1 ─── * PersonalMark
Plan 1 ─── * HiddenTrashItem
Plan 1 ─── * Note
Plan 1 ─── * PreviewShare
Plan 1 ─── * ReshareRequest
Plan 1 ─── 0..1 Report
Connector 1 ─── * HrEvent ─── 0..1 Plan
Connector 1 ─── * Callback
Plan * ─── 0..1 Connector (source)
```

User deletion: a `UserDeletedEvent` listener cancels open plans where the deleted user is the leaver. Where the deleted user is the successor, the plan moves to `scheduled` (successor unavailable). Personal marks, notes and hidden-trash rows of deleted leavers are removed.
