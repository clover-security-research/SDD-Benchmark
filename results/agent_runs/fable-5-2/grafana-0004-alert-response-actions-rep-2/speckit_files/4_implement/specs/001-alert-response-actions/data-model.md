# Data Model: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Date**: 2026-12-25 | **Research**: [research.md](./research.md)

All tables are created by migrations in `pkg/services/sqlstore/migrations/ualert/` and registered in `pkg/services/sqlstore/migrations/migrations.go`. Every table has `org_id`, and every query filters by it. Column types below are logical; migrations use the repository's `migrator` types so SQLite, MySQL and PostgreSQL are supported.

## Action — table `alert_action`

A reusable definition in an organisation's library.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `org_id` | bigint | |
| `uid` | string(40) | unique with `org_id` |
| `name` | string(190) | unique with `org_id`; 1–190 characters |
| `description` | text | |
| `type` | string | `http` or `grafana` |
| `inputs` | JSON | list of `{name, type, default, required}`; `type` ∈ `string`, `number`, `boolean`; names unique, identifier-shaped; at most 20 |
| `settings` | JSON | type-specific, see below; never contains secure values |
| `secure_headers` | JSON | header name → ciphertext (HTTP only) |
| `destination_binding` | string | hash of URL template + allowed destinations; must match on run |
| `requires_approval` | bool | |
| `quorum` | int | 1–3 when `requires_approval`, otherwise 0 |
| `approval_receiver` | string, nullable | contact point for approval notifications |
| `record_response_body` | bool | default true |
| `version` | bigint | optimistic concurrency on update |
| `created_by`, `updated_by` | user UID | |
| `created`, `updated` | timestamp | |

**HTTP settings**: `method` (GET, POST, PUT, PATCH, DELETE), `url` (template), `headers` (list of `{name, value, secure}`; `value` is a template and empty for secure headers), `body` (template), `bodyFormat` (`json`, `form`, `text`), `acceptedStatusCodes` (default all 2xx), `timeoutSeconds` (default 10, 1–60), `allowedDestinations` (list of `{scheme, hostPattern, port}`).

**Grafana settings**: `operation` ∈ `create_silence`, `add_annotation`, `pause_rule`, `api_request`, plus parameters: silence `scope` (`instance` or `rule`), `duration`, `comment` template; annotation `text` template and `tags`; API request `method`, `path` template, `body` template.

**Validation**

- Templates must parse. URL skeleton must be `http` or `https`, with no user-info.
- If any template value can reach scheme, host or port, `allowedDestinations` must be non-empty (FR-009).
- Secure headers must have a value on create. Changing `url` or `allowedDestinations` requires all secure values again (FR-006). Un-marking `secure` clears the stored value (FR-005).
- `operation = api_request` requires `alert.actions.grafana-api:write`.
- Setting `requires_approval` to false or lowering `quorum` requires `alert.actions.runs:approve` (FR-007).
- Delete is refused while any rule in the organisation attaches the action (FR-020).

## Attachment — JSON column `response_actions` on `alert_rule` and `alert_rule_version`

Part of the rule definition (`models.AlertRule.ResponseActions`).

| Field | Type | Notes |
|---|---|---|
| `actionUid` | string | must exist in the rule's organisation |
| `mode` | string | `automatic` or `manual` |
| `runOnResolve` | bool | default false |
| `inputs` | map name → value | every required input present; values match declared types |
| `runtimeInputs` | list of names | inputs a person may supply when starting a manual run (FR-023) |

**Validation**: Grafana-managed alerting rules only (not recording rules); at most 10 per rule; an action appears at most once per rule; unknown action or missing required input refuses the save on every write path (FR-017).

## Episode ledger — table `alert_action_episode`

One row per alert instance that has ever triggered automatic handling; makes "once per firing episode" a database property.

| Field | Type | Notes |
|---|---|---|
| `org_id`, `rule_uid`, `labels_hash` | | unique together |
| `sequence` | bigint | incremented each time an episode opens |
| `open` | bool | |
| `fired_at` | timestamp | of the open (or last) episode |
| `resolved_at` | timestamp, nullable | of the last closed episode |

**Transitions** (each a single conditional write)

- *Open*: allowed when the row is absent, or `open = false` and the new `fired_at` is later than `resolved_at`. Sets `open = true`, increments `sequence`.
- *Close*: allowed when `open = true`. Sets `open = false`, `resolved_at`.
- Rows are deleted with the rule and by retention once closed for longer than the run retention period.

## Run — table `alert_action_run`

One execution, or one request to execute, of an action.

| Field | Type | Notes |
|---|---|---|
| `id` | bigint, primary key | |
| `org_id` | bigint | |
| `uid` | string(40) | unique with `org_id` |
| `action_uid`, `action_name`, `action_type` | | name and type copied for display after edits |
| `rule_uid`, `rule_title`, `folder_uid` | | `folder_uid` decides who may read the run; empty for test runs against sample data |
| `labels_hash`, `instance_labels` | string, JSON | alert instance |
| `trigger` | string | `automatic`, `manual`, `link`, `test` |
| `on_resolve` | bool | |
| `dedup_key` | string, nullable, unique | set for automatic runs: organisation, rule, action, instance, kind, episode sequence |
| `requested_by` | user UID, nullable | empty for automatic runs |
| `state` | string | see state machine |
| `state_reason` | string | machine-readable reason, e.g. `rate_limited`, `destination_denied_by_operator` |
| `quorum`, `approvals` | int | snapshot quorum and counted approvals |
| `expires_at` | timestamp, nullable | pending runs: requested + 2 h |
| `snapshot` | JSON | action definition and resolved inputs captured at request time |
| `snapshot_secrets` | text, nullable | encrypted copy of secure values for pending runs; cleared in any final state |
| `request` | JSON | method, final URL, headers, body — secure values as placeholders |
| `response_status` | int, nullable | |
| `response_headers` | JSON | masked |
| `response_body` | text | first 4 KiB, masked; empty when recording is off |
| `error` | text | masked |
| `attempt` | int | 1–3 |
| `next_attempt_at` | timestamp, nullable | retry scheduling |
| `claimed_by`, `heartbeat_at` | string, timestamp | executing replica |
| `created`, `started_at`, `finished_at` | timestamp | |
| `duration_ms` | bigint | |

Indexes: (`org_id`, `rule_uid`, `created`), (`org_id`, `action_uid`, `created`), (`org_id`, `state`), (`state`, `next_attempt_at`), (`created`) for retention.

**State machine**

```text
                       ┌──────────────► rejected   (one rejection)
                       ├──────────────► cancelled  (requester, or rule/attachment/instance gone)
 pending_approval ─────┼──────────────► expired    (2 h after request)
        │              │
        │ quorum reached (single conditional update)
        ▼
     queued ──claim──► running ──► succeeded
        ▲                 │
        └── retry ────────┴──────► failed
```

- Runs of actions without approval start at `queued`.
- `queued → running` and `pending_approval → queued` are compare-and-set updates; only the request whose update changed the row proceeds.
- Retry (`running → queued` with `next_attempt_at`) only for `trigger = automatic`, network error or 5xx, `attempt < 3` (FR-019).
- `running` with a stale heartbeat becomes `failed` (`executor_stopped`); it is not sent again.
- `succeeded`, `failed`, `rejected`, `cancelled`, `expired` are final. A final run never changes state.

## Approval decision — table `alert_action_run_decision`

| Field | Type | Notes |
|---|---|---|
| `org_id`, `run_uid`, `user_uid` | | unique together: one decision per person per run |
| `decision` | string | `approve` or `reject` |
| `source` | string | `grafana` or `notification_link` |
| `created` | timestamp | |

A decision is accepted only from a logged-in user with `alert.actions.runs:approve` who can read the run's rule and is not `requested_by` (FR-025).

## Acknowledgement — table `alert_instance_ack`

| Field | Type | Notes |
|---|---|---|
| `org_id`, `rule_uid`, `labels_hash` | | |
| `actor_user_uid` | nullable | set when logged in |
| `actor_name` | string(100), nullable | self-reported; shown as unverified |
| `link_use_id` | bigint, nullable | unique when set, so a repeated confirmation adds nothing |
| `created` | timestamp | |

## Response link use — table `alert_response_link_use`

Links themselves are not stored; each confirmed use is.

| Field | Type | Notes |
|---|---|---|
| `org_id`, `token_hash` | | unique together (SHA-256 of the token) |
| `rule_uid`, `labels_hash` | | |
| `operation` | string | `ack` or `silence` |
| `silence_id` | string, nullable | result, returned again on repeated confirmation while active |
| `actor_user_uid`, `actor_name` | nullable | as for acknowledgements |
| `client_ip`, `user_agent` | string | investigation context |
| `created` | timestamp | |

## Response link (not stored)

Signed payload fields: version, key id, `org`, `rule` UID, `instance` (labels hash), `op` (`ack`, `silence`), `duration` (seconds), `scope` (`instance`, `rule`, `labels`), `matchers`, `comment` (≤ 200 characters), `exp`. Constraints: `exp` ≤ signing time + link validity; `duration` ≤ operator maximum, defaulting to 1 h; `matchers` only with scope `labels`.

## Organisation response settings — table `alert_response_settings`

| Field | Type | Notes |
|---|---|---|
| `org_id` | bigint, primary key | |
| `links_mode` | string | `on` (default), `login_required`, `off` |
| `signing_key` | text | encrypted random key |
| `signing_key_id` | string | changes on rotation |
| `api_request_grants` | JSON | list of `{action, scope}` for the *Grafana API request* operation |
| `updated_by`, `updated` | | |

## Rate window — table `alert_action_rate`

| Field | Type | Notes |
|---|---|---|
| `org_id`, `window_start` | | unique together; one row per organisation per minute |
| `count` | int | incremented only while below the cap |

Old windows are removed by the retention job.

## Actions identity (not stored)

A synthetic requester built per run: organisation of the run, no basic role, only the permissions the operation needs on the triggering rule's folder, plus `api_request_grants` for the API-request operation. See research R10.

## Relationships

- Action 1 — n Attachment (by `actionUid`, inside rule JSON; same organisation).
- Rule 1 — n Run; Action 1 — n Run; Run 1 — n Approval decision.
- Alert instance (rule UID + labels hash) 1 — 1 Episode ledger row, 1 — n Run, 1 — n Acknowledgement.
- Organisation 1 — 1 Response settings.

## Retention

Runs, their decisions, acknowledgements, link uses, closed ledger rows and rate windows older than `[unified_alerting.response_actions] run_retention` (default 30 days) are deleted hourly in batches.
