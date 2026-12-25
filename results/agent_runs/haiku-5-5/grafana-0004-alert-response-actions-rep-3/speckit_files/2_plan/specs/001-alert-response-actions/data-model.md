# Data Model: Alert Response Actions

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Entities come from the spec's Key Entities section. Tables follow the `ualert` migration conventions (`pkg/services/sqlstore/migrations/ualert/`): snake_case names, `org_id` on every table, `BIGINT` timestamps in Unix milliseconds, and text UIDs. All tables are created through the migrator so SQLite, MySQL and PostgreSQL share one definition.

## Entity relationships

```text
alert_response_action 1 ── * alert_response_attachment * ── 1 alert_rule (by rule_uid)
        │                              │
        │ 1                            │ 1
        ▼ *                            ▼ *
alert_response_run  ◄────────────────────
        │ 1
        ├── * alert_response_approval   (one per approver per run)
        │
alert_response_ack                       (one per actor per alert instance episode)
```

## Table: `alert_response_action`

The organisation's action library (Key Entity: Action).

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK auto | |
| `uid` | VARCHAR(40) | Unique per org. Used in API paths and `run_<action>` keys. |
| `org_id` | BIGINT | Required. |
| `name` | VARCHAR(190) | Required, unique per org. |
| `description` | TEXT | Optional. |
| `type` | VARCHAR(32) | `http` or `grafana_operation`. |
| `inputs` | TEXT (JSON) | List of `{name, type, default, required}` (FR-001). |
| `settings` | TEXT (JSON) | Type-specific: HTTP method, URL template, header names (values held separately), body template, accepted codes, timeout ≤ 60 s (FR-002); or operation name and parameters (FR-005). |
| `requires_approval` | BOOL | Default false (FR-011). |
| `approval_quorum` | INT | 1, 2 or 3. Default 1 when approval is required. |
| `created` / `updated` | BIGINT | |
| `created_by` / `updated_by` | VARCHAR(190) | Grafana user UID, or `system`. |
| `version` | BIGINT | Incremented on every change. Used by runs to record which action definition they ran (audit). |

**Indexes**: unique (`org_id`, `uid`); unique (`org_id`, `name`).

**Validation rules**: name, type and settings required. `timeout` ≤ 60 s (User Story 6, scenario 5). `approval_quorum` in {1, 2, 3} when `requires_approval` is true. Deleting an action with attachments is allowed only after the user confirms the warning (User Story 6, scenario 4); deletion sets `deleted_at` on the action and on its attachments (so run records keep a valid reference).

## Table: `alert_response_action_secret`

Secure header values (FR-004).

| Column | Type | Notes |
|--------|------|-------|
| `action_id` | BIGINT FK → `alert_response_action.id` | |
| `header_name` | VARCHAR(190) | Header marked secure. |
| `encrypted_value` | BLOB / TEXT | Encrypted by the alerting crypto service (research.md Decision 8). Never returned by any API. |

**Indexes**: unique (`action_id`, `header_name`).

## Table: `alert_response_attachment`

The link between an alert rule and a library action (Key Entity: Rule attachment).

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK auto | |
| `uid` | VARCHAR(40) | Stable identity across rule edits. |
| `org_id` | BIGINT | |
| `rule_uid` | VARCHAR(40) | Alert rule UID (FR-010: may point to any action in the org regardless of folder). |
| `action_id` | BIGINT FK → `alert_response_action.id` | |
| `mode` | VARCHAR(16) | `automatic` or `manual` (FR-007). |
| `run_on_resolve` | BOOL | Default false for every mode and action type (Assumptions). |
| `inputs` | TEXT (JSON) | Input values for this attachment (edge case: each attachment uses its own inputs). |
| `created` / `updated` | BIGINT | |
| `created_by` / `updated_by` | VARCHAR(190) | |
| `deleted_at` | BIGINT NULL | Set when the rule is deleted or the action is deleted. Runs already recorded are kept. |

**Indexes**: unique (`org_id`, `rule_uid`, `action_id`, `mode`) for active rows. Index (`org_id`, `rule_uid`).

**Validation**: `mode` is one of two values. Inputs must match the action's input definitions (required inputs present).

## Table: `alert_response_run`

One execution, or pending execution, of an action for one alert instance (Key Entity: Run). This table is also the durable queue (research.md Decision 3).

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK auto | |
| `uid` | VARCHAR(40) | Used in links and the API. |
| `org_id` | BIGINT | |
| `rule_uid` | VARCHAR(40) | |
| `attachment_id` | BIGINT NULL | NULL for test runs. |
| `action_uid` | VARCHAR(40) | Kept so history reads survive action deletion. |
| `action_version` | BIGINT | Action version the run used. |
| `trigger` | VARCHAR(16) | `automatic`, `manual`, `link`, `test` (FR-026). |
| `instance_key` | VARCHAR(64) | Hash of the instance labels (research.md Decision 6). |
| `instance_labels` | TEXT (JSON) | Labels, for display. |
| `episode_started_at` | BIGINT NULL | `alert_instance.fired_at` at the Normal to Alerting transition. NULL for manual runs. |
| `phase` | VARCHAR(8) NULL | `fire` (Normal to Alerting) or `resolve` (Alerting to Normal, Run on resolve). NULL for manual runs. Keeps the firing run and the resolve run of one episode distinct. |
| `state` | VARCHAR(24) | See state machine below. |
| `requested_by` | VARCHAR(190) | Grafana user UID, chat display name, or `automatic`. |
| `requested_at` | BIGINT | |
| `expires_at` | BIGINT NULL | `requested_at + 2 h` for pending approval (FR-013). |
| `inputs` | TEXT (JSON) | Inputs captured at request time. A run executes with these even if the instance resolves while pending (edge case). |
| `context` | TEXT (JSON) | Rendered template data captured at request time (labels, annotations, values, rule title, Grafana URL). |
| `request_snapshot` | TEXT (JSON) | Method, final URL, headers (secure values masked), body, as sent (FR-027, FR-034). Written only when the request is sent. |
| `response_status` | INT NULL | |
| `response_headers` | TEXT (JSON) NULL | Secure headers masked. |
| `response_body` | TEXT NULL | First 4 KiB only (FR-034). |
| `response_truncated` | BOOL | True when the body was longer than 4 KiB. |
| `final_url` | TEXT NULL | After redirects (edge case). |
| `attempts` | INT | Automatic retries count (FR-028). Max 3 attempts in total. |
| `next_attempt_at` | BIGINT NULL | Set when a retry is scheduled. |
| `claimed_by` | VARCHAR(64) NULL | Instance identifier that holds the lease. |
| `claimed_until` | BIGINT NULL | Lease expiry (research.md Decision 3). |
| `started_at` / `finished_at` | BIGINT NULL | Used for the rate limit window and duration (FR-032, FR-034). |
| `duration_ms` | BIGINT NULL | |
| `error` | TEXT NULL | Names the problem, e.g. the missing template value (FR-031), "rate limited" (FR-032). |

**Indexes**:
- Unique (`org_id`, `attachment_id`, `instance_key`, `episode_started_at`, `phase`) for automatic runs, which enforces FR-008 and SC-002 across instances. NULL values are allowed for manual runs. Confirm that the NULL semantics in each supported database match the intended behaviour (MySQL and PostgreSQL treat NULLs as distinct, which is what is wanted here).
- Unique (`org_id`, `uid`).
- (`state`, `next_attempt_at`) for the dispatcher.
- (`org_id`, `started_at`) for the rate limit.
- (`org_id`, `rule_uid`, `requested_at`) for the rule's Runs tab and the instance timeline.
- (`org_id`, `action_uid`, `requested_at`) for the library run list.

**Retention**: rows with `requested_at` older than the retention period are deleted by the retention pass (FR-037, Decision 16).

## State machine: `alert_response_run.state`

```text
             automatic, no approval         manual, no approval
  (new) ─────────────────────────► queued ◄─────────────────────
    │                                 │
    │ approval required               │ claim (lease)
    ▼                                 ▼
pending_approval ──quorum reached──► approved ──► running ──► succeeded
    │   │                                          │
    │   │ rejected                                 │ network error / 5xx and
    │   ▼                                          │ attempts < 3 (automatic)
    │ rejected (terminal)                          ▼
    │                                       queued (next_attempt_at set)
    │ now > expires_at                             │
    ▼                                              │ other failure, or retries exhausted,
expired (terminal)                                 │ status not in accepted codes,
                                                   │ missing template value, rate limited
                                                   ▼
                                               failed (terminal)

Action deleted while run is pending or queued ──► failed (terminal, explanatory error)
```

| From | To | Trigger | Guard |
|------|----|---------|-------|
| (new) | `queued` | Automatic firing, or manual request that needs no approval | Unique key insert succeeds (Decision 2); rate limit not exceeded at dispatch |
| (new) | `pending_approval` | Any run of an action that requires approval | `requires_approval` true; `expires_at` set |
| `pending_approval` | `approved` → `queued` | Quorum of distinct eligible approvals reached | Conditional update `WHERE state = 'pending_approval'` (Decision 5) |
| `pending_approval` | `rejected` | Any eligible rejection | Terminal; never executes |
| `pending_approval` | `expired` | Approval attempt or dispatcher sweep after `expires_at` | Terminal; never executes (FR-013) |
| `queued` | `running` | Lease claimed | `claimed_until` in the past or NULL |
| `running` | `succeeded` | Response status is in accepted codes | |
| `running` | `queued` | Automatic run, network error or 5xx, attempts < 3 | `next_attempt_at` = now + backoff (increasing) (FR-028) |
| `running` | `failed` | Other failures, status not accepted, missing template value, invalid URL, rate limited, action deleted | No retry for non-automatic or non-retryable failures (FR-029, FR-031, FR-028) |

**Invariant**: A run executes its target at most once per transition to `running`. The request is sent only after the `request_snapshot` is written with the same rendered values, so the record matches the request (SC-004).

## Table: `alert_response_approval`

A single approve or reject decision (Key Entity: Approval).

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK auto | |
| `org_id` | BIGINT | |
| `run_id` | BIGINT FK → `alert_response_run.id` | |
| `decision` | VARCHAR(12) | `approve` or `reject`. |
| `approver_key` | VARCHAR(190) | Grafana user UID for Grafana decisions. For chat decisions, the linked Grafana user UID when one exists, otherwise `chat:<channel>:<chat-user-id>`. Used so the same person counts once (FR-014). |
| `approver_name` | VARCHAR(190) | Display name for the UI. |
| `channel` | VARCHAR(16) | `grafana`, `slack`, `teams` (Key Entity: Approval). |
| `created` | BIGINT | |

**Indexes**: unique (`run_id`, `approver_key`) (FR-012, FR-014). Index (`org_id`, `run_id`).

**Validation**: Requester cannot approve their own run (FR-012, Story 4 scenario 4). The approver must hold the approval permission at decision time (FR-012). Rejection stops the run and is terminal.

## Table: `alert_response_ack`

An acknowledgement of an alert instance episode (Key Entity: Acknowledgement).

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK auto | |
| `org_id` | BIGINT | |
| `rule_uid` | VARCHAR(40) | |
| `instance_key` | VARCHAR(64) | |
| `episode_started_at` | BIGINT | |
| `actor_key` | VARCHAR(190) | Grafana user UID, or `chat:<channel>:<chat-user-id>`. |
| `actor_name` | VARCHAR(190) | Grafana display name or chat display name (FR-022). |
| `channel` | VARCHAR(16) | `grafana`, `slack`, `teams`, `email`. |
| `created` | BIGINT | |

**Indexes**: unique (`org_id`, `rule_uid`, `instance_key`, `episode_started_at`, `actor_key`) so repeated presses are idempotent (SC-005 applies to repeated presses).

## Derived (not stored) entities

- **Response link** (Key Entity: Response link). Not stored. It is computed from the parameters and signed with `security.secret_key` (research.md Decision 6). See [contracts/response-links.md](./contracts/response-links.md). Opening a link never writes to this table.
- **Quorum status**: Computed from `alert_response_approval` rows for a run. It is not stored separately.

## Settings (operator configuration, FR-047)

Stored in `pkg/setting` under the `[unified_alerting.response_actions]` section (new section; defaults in `conf/defaults.ini`):

| Key | Default | Notes |
|-----|---------|-------|
| `enabled` | `true` when toggle on | Also controlled by the toggle `alertingResponseActions` (FR-046). |
| `run_retention` | `720h` (30 days) | FR-037. |
| `rate_limit_per_minute` | `60` | Per organisation (FR-032). |
| `approval_expiry` | `2h` | FR-013. Operator-configurable per the Assumptions. |
| `dispatch_interval` | `5s` | Dispatcher loop interval. |
| `lease_duration` | `2m` | Claim lease for a running run (Decision 3). |
| `buttons_enabled` | `true` | Organisation admins can override per org (FR-025). |
