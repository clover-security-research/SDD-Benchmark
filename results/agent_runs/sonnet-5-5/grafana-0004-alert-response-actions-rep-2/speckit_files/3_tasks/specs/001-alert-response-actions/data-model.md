# Data Model: Alert Response Actions

Types live in `pkg/services/ngalert/models/response_action.go`; tables are created in `pkg/services/sqlstore/migrations/ualert/response_actions_mig.go`. All tables carry `org_id`. Timestamps are stored as UTC.

## Action (`alert_response_action`)

| Field | Type | Rules |
|-------|------|-------|
| id | bigint PK | |
| uid | varchar(40) | unique per org |
| org_id | bigint | |
| name | varchar(190) | unique `(org_id, name)`, required (FR-001) |
| description | text | |
| type | `http` \| `grafana` | |
| inputs | JSON `[]Input` | `Input{name, type(string\|number\|bool), default, required}`; names unique, valid identifiers |
| settings | JSON | type-specific (below) |
| secure_settings | encrypted blob | header name → value; never serialized to API (FR-004) |
| requires_approval | bool | forced true for `grafana` + `api_request` (FR-036) |
| quorum | smallint | 1..3, only meaningful when requires_approval |
| created_by / updated_by | varchar | user UID, informational only; never used for authorization (FR-027) |
| created, updated | datetime | |
| version | bigint | optimistic concurrency |

**HTTP settings**: `method`, `url` (template), `headers[] {name, value(template), secure}`, `body` (template), `accepted_status` (list of codes/ranges, default `2xx`), `timeout_seconds` (1..60, default 10).

**Grafana settings**: `operation` ∈ `create_silence | add_annotation | pause_rule | api_request`, plus operation parameters (silence duration/matcher template; annotation text/tags template; API `method`, `path`, `body` template).

**Validation**: template syntax checked on save with error location (US6.4); timeout > 60 refused (US6.6); no template expression in URL host when a secure header exists, and rendered scheme restricted to http/https (FR-031); `api_request` create/update requires Admin and forces approval (FR-036).

**Deletion**: refused while any non-deleted rule references `uid` (FR-007). The check scans `alert_rule.response_actions`; the error lists the rule UIDs and titles.

## Action attachment (embedded in rule; `alert_rule.response_actions` and `alert_rule_version.response_actions`, JSON)

| Field | Type | Rules |
|-------|------|-------|
| action_uid | string | must exist in the org at save time |
| mode | `automatic` \| `manual` | |
| inputs | map[string]string | values for the action's declared inputs; required inputs must be non-empty (US7.1) |
| on_resolve | bool | default false (FR-008) |

Attachments are unique per `(rule, action_uid)`. Only Grafana-managed rules carry the field.

## Episode (`alert_response_episode`)

PK `(org_id, rule_uid, instance_fp)`.

| Field | Type |
|-------|------|
| status | `firing` \| `normal` |
| episode_seq | bigint, incremented on each Normal→firing claim |
| transitioned_at | datetime (the transition's evaluation time; stale claims are ignored) |

State transitions: `(absent) → firing(seq=1) → normal(seq=1) → firing(seq=2) …`. A claim is valid only when it changes `status`. This is the exactly-once gate (research R1). Rows are removed with the rule and by retention when `normal` and older than the retention period.

## Run (`alert_response_run`)

| Field | Type | Notes |
|-------|------|-------|
| id | bigint PK | |
| uid | varchar(40) | unique, used in URLs |
| org_id, rule_uid, instance_fp | | instance labels stored as JSON in `instance_labels` |
| action_uid, action_name | | name copied so history survives deletion |
| action_type | `http` \| `grafana` | |
| trigger | `automatic` \| `manual` \| `link` \| `test` | |
| phase | `firing` \| `resolved` \| `manual` \| `test` | |
| episode_seq | bigint | 0 for manual/test |
| dedupe_key | varchar(255) | **unique**: `org/rule/fp/episode/action/phase` for automatic runs; unique random for others |
| state | see below | |
| requested_by | JSON `{type: user\|link\|system, id, name, verified}` | |
| quorum | smallint | 0 when no approval |
| expires_at | datetime, nullable | created + 2 h while pending approval |
| request | JSON | rendered method, final URL, headers, body; **secure values masked** |
| secure_snapshot | encrypted blob | frozen secure header values for execution; never returned |
| response | JSON | status, headers, first 4 KiB of body (secure-looking headers are not masked in responses; see spec 21) |
| attempts | JSON `[]{started, duration_ms, status, error}` | at most 3 |
| error | text | |
| identity | varchar | actions service account login for `grafana` type (FR-037) |
| started, finished | datetime nullable | |
| lease_until | datetime nullable | worker lease |
| version | bigint | optimistic concurrency |
| created | datetime | indexed `(org_id, created)` for retention and rate cap |

**State machine**

```text
 create ─┬─(requires approval)──► pending_approval ─┬─(quorum met)──► queued ─► running ─┬─► succeeded
         │                                         ├─(any reject)──► rejected            └─► failed
         │                                         └─(expires_at)──► expired
         ├─(no approval)────────► queued
         └─(rate cap exceeded / render error / invalid URL)──► failed
```

`running` past `lease_until` becomes `failed` ("interrupted"); it is never re-sent. `succeeded`, `failed`, `rejected`, `expired` are terminal. Pending runs keep going if the instance resolved; they fail at execution if the action is no longer attached or the rule is gone (edge cases).

Indexes: unique `dedupe_key`; `(org_id, rule_uid, created)`; `(org_id, state)`; `(org_id, created)`.

## Approval (`alert_response_approval`)

| Field | Type |
|-------|------|
| id | bigint PK |
| run_id | bigint, FK to run |
| approver_key | varchar: `user:<uid>` (approvers always have a login, FR-017) |
| decision | `approve` \| `reject` |
| source | `ui` \| `api` \| `link-redirect` |
| created | datetime |

Unique `(run_id, approver_key)`. Counting excludes the requester's key and requires the approve permission at decision time. Rows are removed with their run.

## Acknowledgement (`alert_response_ack`)

| Field | Type |
|-------|------|
| id | bigint PK |
| org_id, rule_uid, instance_fp | |
| by_type | `user` \| `unverified_name` |
| by_id / by_name | user UID or free-text name, display flagged unverified |
| source | `link` \| `ui` |
| created | datetime |

Repeat acknowledgements are accepted and recorded harmlessly. Retained like runs.

## Response link (not stored)

Signed payload (see [contracts/response-links.md](./contracts/response-links.md)): `v, org, rule_uid, fp, op, params`. Org-level on/off switch is read from the org's alertmanager configuration settings store as a boolean `response_buttons_enabled` (default true), edited in Alerting settings (FR-024).

## Actions identity

Service account `grafana-alerting-actions` per org, no basic role; permissions built in memory per run (research R8). Its login is stored on Grafana-type runs.

## Relationships

```text
Rule 1 ── * Attachment (embedded JSON) * ── 1 Action
Rule 1 ── * Episode (per instance) 1 ── * Run
Action 1 ── * Run        Run 1 ── * Approval        Rule+Instance 1 ── * Ack
```

## Settings

`[unified_alerting.response_actions]`: `enabled` (default true when the toggle is on), `run_retention` (default `720h`), `max_runs_per_minute` (default 60), `max_silence_duration` (default `168h`), `pending_approval_ttl` (default `2h`, kept internal-only unless needed).
