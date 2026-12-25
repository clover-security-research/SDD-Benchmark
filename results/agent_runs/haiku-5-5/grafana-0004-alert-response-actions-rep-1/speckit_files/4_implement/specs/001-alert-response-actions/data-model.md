# Data Model: Alert Response Actions

**Feature**: `001-alert-response-actions` | **Research**: [research.md](./research.md) | **Plan**: [plan.md](./plan.md)

All tables are created by a new migration file in `pkg/services/sqlstore/migrations/ualert/` and registered from `ualert.go`. Column types follow the existing `ngalert_*` tables in `tables.go`. Every table carries `org_id`. Timestamps are stored as UTC.

## Entities

### ResponseAction (`ngalert_response_action`)

An org-wide reusable definition (spec Key Entities: Action).

| Field | Type | Notes |
|---|---|---|
| `uid` | string(40), PK with `org_id` | Unique per org |
| `org_id` | int64 | Index |
| `name` | string(190) | Unique per org; required |
| `description` | text | Optional |
| `type` | string(16) | `http` or `grafana` |
| `settings` | text (JSON) | Type-specific. HTTP: method, URL template, header templates (non-secure), body template, accepted status codes, timeout seconds (default 10, max 60). Grafana: operation (`create_silence`, `add_annotation`, `pause_rule`, `grafana_api_request`) and its parameters |
| `secure_settings` | text (encrypted JSON) | Secure header values, encrypted with the secrets service (FR-004) |
| `inputs` | text (JSON) | List of `{name, type, default, required}` (FR-001) |
| `approval_required` | bool | FR-014 |
| `approval_quorum` | int | 1, 2 or 3; meaningful only when `approval_required` |
| `created_by`, `updated_by` | string | Identity text |
| `created`, `updated` | datetime | |
| `version` | int | Optimistic concurrency for edits |

**Validation rules**

- `name` is required and unique per org.
- `type` is one of `http` or `grafana`.
- HTTP `timeout` must be 1–60 seconds. A value above 60 is refused with a clear message (US5.3, FR-002).
- Accepted status codes default to 2xx when empty (FR-002).
- Each header is either plain or secure. Secure values are only accepted on write and are never returned (FR-004).
- `approval_quorum` is 1–3 when approval is required (FR-014).
- Deletion is refused while any `RuleResponseAction` references the action; the error lists the referencing rules (US5.5).

### ActionInput (embedded in `ResponseAction.inputs`, values in attachments)

| Field | Type | Notes |
|---|---|---|
| `name` | string | Unique within the action |
| `type` | string | `string`, `number`, `bool` |
| `default` | string | Optional |
| `required` | bool | An attachment must supply a value when required and no default exists |

### RuleResponseAction (`ngalert_rule_response_action`)

The attachment of an action to a rule (spec Key Entities: Attachment).

| Field | Type | Notes |
|---|---|---|
| `uid` | string(40), PK with `org_id` | |
| `org_id` | int64 | |
| `rule_uid` | string(40) | Index. FK-like reference to `alert_rule.uid`; cascades on rule delete in the service layer |
| `action_uid` | string(40) | Index. References `ngalert_response_action.uid` |
| `mode` | string(16) | `automatic` or `manual` |
| `run_on_resolve` | bool | Default false for every mode and action type (spec Assumptions) |
| `input_values` | text (JSON) | `{name: value}` |
| `created`, `updated` | datetime | |

**Rules**

- Only Grafana-managed rules can have attachments (FR-042). Data-source-managed rules are refused with a clear message.
- Rule updates that omit attachments keep the existing rows (FR-041).
- Changing an attachment does not change the episode of runs already created.

### ResponseActionRun (`ngalert_response_action_run`)

One execution request for one action against one alert instance (spec Key Entities: Run). Retained for the configured period (FR-034).

| Field | Type | Notes |
|---|---|---|
| `uid` | string(40), PK | |
| `org_id` | int64 | Index with `created` for retention and rate-cap queries |
| `rule_uid` | string(40) | Index with `org_id` |
| `action_uid` | string(40) | Snapshot of action name also stored (see `action_name`) |
| `action_name` | string(190) | Name at run time, so history survives renames |
| `action_type` | string(16) | `http` or `grafana` |
| `attachment_uid` | string(40), nullable | Null for test runs |
| `fingerprint` | string(16) | Alert instance fingerprint |
| `instance_labels` | text (JSON) | Labels at run time |
| `trigger` | string(16) | `automatic`, `manual`, `link`, `test` |
| `requested_by` | string | Grafana user UID, chat display name, or `automatic` |
| `dedupe_key` | string(255), nullable | Set only for automatic runs. Unique with `org_id` (R2) |
| `episode_start` | datetime, nullable | `StartsAt` of the firing episode (automatic runs) |
| `state` | string(24) | `pending_approval`, `running`, `succeeded`, `failed`, `rejected`, `expired` (see state machine) |
| `failure_reason` | string(64), nullable | `http_status`, `network_error`, `timeout`, `interrupted`, `rate_limited`, `rule_not_firing`, `target_error`, `operation_error`, `expired`, `rejected` |
| `quorum` | int | Copied from the action at request time |
| `expires_at` | datetime, nullable | `created + 2h` when pending approval |
| `request_method` | string(8) | As sent |
| `request_url` | text | Final URL after redirects (edge case: redirects) |
| `request_headers` | text (JSON) | As sent; secure values replaced with `<secure>` (R4) |
| `request_body` | text | As sent |
| `response_status` | int, nullable | |
| `response_headers` | text (JSON) | |
| `response_body` | text | First 4 KiB only (FR-031) |
| `attempts` | int | 1 for the first attempt, up to 3 for automatic runs |
| `error_message` | text | Human-readable error (timeout, etc.) |
| `started_at`, `finished_at` | datetime, nullable | |
| `created`, `updated` | datetime | |
| `version` | int | Conditional update for state transitions |

**Indexes**

- Unique `(org_id, dedupe_key)`. Nulls are distinct in all three databases, so manual and test runs do not collide (FR-036).
- `(org_id, rule_uid, created)` for the rule's Runs tab.
- `(org_id, created)` for the cross-rule Runs page and the rate cap.
- `(org_id, state, expires_at)` for the expiry sweep.

### ResponseActionRunApproval (`ngalert_response_action_approval`)

One decision on one run (spec Key Entities: Approval).

| Field | Type | Notes |
|---|---|---|
| `id` | int64 PK | |
| `org_id` | int64 | |
| `run_uid` | string(40) | Index |
| `decision` | string(8) | `approve` or `reject` |
| `approver_key` | string(255) | Grafana user UID, or `chat:<source>:<display name>` for chat decisions (informational only) |
| `source` | string(16) | `grafana`, `slack`, `teams` |
| `created` | datetime | |

**Constraints**

- Unique `(run_uid, approver_key)`. A repeated approval returns "Already approved by you" without an error (FR-018).
- Approvals are refused for runs not in `pending_approval` or past `expires_at` (FR-017).

### Acknowledgement (recorded on the state history timeline)

Acknowledgements and silences from links are written as events on the alert instance timeline (FR-028). **Verified (T008)**: the timeline is the annotation-based state history. `pkg/services/ngalert/state/historian/annotation.go:217-240` builds `annotations.Item` values with `AlertID`, `AlertUID`, `OrgID`, `PrevState`, `NewState`, `Text`, `Data`, `Tags` and `Epoch`. The annotation store interface (`annotation.go:65-66`) has `Save` for `[]annotations.Item`, so an acknowledgement or silence event can be written through it without a new historian interface.
- **Caveat**: the backend is configurable. `pkg/services/ngalert/ngalert.go` (`configureHistorianBackend`, multi-backend at `:880`) can use Loki (`historian/loki.go` `RemoteLokiBackend`). An annotation-only write does not appear in a Loki-backed timeline, so the Loki path needs its own decision.
- **Decision**: write the event as an annotation with a `response_action` tag and the fields below in `Data`, plus a Loki record when Loki is configured. There is still no separate acknowledgement table.

| Field | Type | Notes |
|---|---|---|
| `actor` | string | Grafana identity, or chat display name with source |
| `actor_source` | string | `grafana`, `slack`, `teams`, `email` |
| `operation` | string | `acknowledge`, `silence` |
| `fingerprint`, `rule_uid`, `org_id` | | Alert reference |
| `time` | datetime | |

### Silence (existing)

Silences are created through the existing Alertmanager silence service (`RouteCreateSilence` path), not a new table. A silence created from a link uses the scope, matchers and duration from the link (FR-027). Silences run under the **Alerting actions** identity (FR-040).

### Response link token (not persisted)

| Field | Notes |
|---|---|
| `v` | Payload version, `1` |
| `org` | Org ID |
| `rule` | Rule UID |
| `fp` | Instance fingerprint |
| `op` | `acknowledge`, `silence`, `run`, `approve` |
| `action` | Action UID (run and approve only) |
| `run` | Run UID (approve only) |
| `dur`, `scope`, `matchers`, `comment` | Silence parameters |
| `iat` | Issue time |

The token is signed as described in `research.md` R5. It is not stored; validity depends only on the signature and that the rule exists.

## State transitions

### Run state machine

```text
                     requested (automatic or manual)
                                 │
          ┌───────── action requires approval? ───────────┐
          │ yes                                           │ no
          ▼                                               ▼
   pending_approval ──── quorum met ────► running ◄── (direct)
     │   │   │                              │
     │   │   └─ reject ──► rejected         ├─ 2xx accepted ─► succeeded
     │   └──── 2h passed ─► expired         ├─ network/5xx (automatic) ─► retry (max 2) ─► running
     │                                      ├─ other failure ─► failed
     └── (no state change on repeated       ├─ timeout ─► failed (timeout)
         or refused approvals)              ├─ rate cap reached ─► failed (rate_limited), created as failed
                                            └─ process restart while running ─► failed (interrupted)
```

**Rules**

- `pending_approval → running` is a conditional update (`WHERE state = 'pending_approval'`), so only one concurrent approver starts execution (R6).
- `expired` and `rejected` are terminal. The target is never called from these states (FR-017, FR-019).
- A `rate_limited` run is recorded, never dropped (FR-047).
- Manual runs for an instance that is not Alerting are refused before a run row is created (FR-012).

### Approval outcome rules

| Situation | Result |
|---|---|
| Requester approves a manual run | Refused; run stays pending (US3.2, FR-015) |
| Same user approves again | "Already approved by you"; no new count (FR-018) |
| Approver lacks the approve permission | Refused (US3.7) |
| Approval after `expires_at` | Refused; run stays `expired` (edge case) |
| Quorum reached | Run moves to `running` and executes in the same request (FR-016) |

## Relationships

- `ResponseAction` 1 ── * `RuleResponseAction` (an action can be attached to many rules; deletion is refused while attached)
- `Rule` 1 ── * `RuleResponseAction` (managed in the rule's attachment list)
- `ResponseAction` 1 ── * `ResponseActionRun` (snapshot of name and type kept on the run)
- `ResponseActionRun` 1 ── * `ResponseActionRunApproval`
- `ResponseActionRun` * ── 1 alert instance (identified by rule UID and fingerprint; not a foreign key, since instance state is transient)

## Retention

- A periodic job deletes `ngalert_response_action_run` rows (and their approvals) with `created` older than the configured retention, default 30 days (FR-034, SC-008). Retention is an instance-operator setting. The API omits rows past retention even before the job has run.
